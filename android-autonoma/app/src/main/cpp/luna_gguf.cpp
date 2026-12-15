#include "luna_gguf.hpp"
#include "llama.h"
#include <algorithm>
#include <array>
#include <chrono>
#ifdef __ANDROID__
#include <android/log.h>
#endif
#include <cstdio>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <vector>

namespace {
using Clock = std::chrono::steady_clock;
void trace_asset(bool qa, const char *phase, Clock::time_point start, int tokens = 0) {
#ifdef __ANDROID__
    if (!qa) return;
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - start).count();
    __android_log_print(ANDROID_LOG_INFO, "LunaAssetQA", "phase=%s elapsed_ms=%lld tokens=%d",
                        phase, static_cast<long long>(ms), tokens);
#endif
}
constexpr int BATCH = 128;
constexpr int MAX_TEXT_BYTES = 10000;
constexpr int MAX_OUTPUT_BYTES = 8192;
std::once_flag backend_init;
std::mutex instance_mutex;
bool aborted(void *state) {
    return static_cast<std::atomic_bool *>(state)->load(std::memory_order_relaxed);
}

void no_logs(enum ggml_log_level, const char *, void *) {
    // Metadata and local paths do not leave the app through llama.cpp logging.
}

std::string wrap_qwen(const std::string &input) {
    // The pinned model uses ChatML. Neutralize model control-token introducers in input.
    std::string safe;
    for (unsigned char ch : input) {
        if (ch == '<') safe += u8"‹";
        else if (ch) safe += static_cast<char>(ch);
    }
    return "<|im_start|>system\nEres Luna, una asistente local. Responde a la solicitud con claridad. "
           "No inventes acciones ni fuentes.<|im_end|>\n<|im_start|>user\n" + safe +
           "<|im_end|>\n<|im_start|>assistant\n";
}

void decode(llama_context *ctx, llama_batch_ext *b, const llama_token *tokens, int count,
            llama_pos offset, bool logits) {
    llama_batch_ext_clear(b);
    for (int i = 0; i < count; ++i) {
        const auto idx = llama_batch_ext_add_token(b, 0, tokens[i]);
        const llama_pos pos = offset + i;
        if (idx < 0 || !llama_batch_ext_set_pos(b, idx, &pos))
            throw std::runtime_error("No se pudo preparar el contexto local.");
    }
    llama_batch_ext_set_output_logits(b, count - 1, logits);
    if (llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, b))
        throw std::runtime_error("No se pudo evaluar el contexto local.");
}
}

static std::string generate(const std::string &path, FILE * embedded,
                            const std::string &user_text, int threads, std::atomic_bool &cancelled,
                            bool trace = false) {
    const auto start = Clock::now();
    if (user_text.empty() || user_text.size() > MAX_TEXT_BYTES)
        throw std::runtime_error("El mensaje supera el límite local.");
    std::lock_guard<std::mutex> one(instance_mutex);
    if (aborted(&cancelled)) return {};
    std::call_once(backend_init, [] { llama_log_set(no_logs, nullptr); llama_backend_init(); });
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.load_mode = LLAMA_LOAD_MODE_MMAP;
    mp.progress_callback = [](float, void *state) { return !aborted(state); };
    mp.progress_callback_user_data = &cancelled;
    using Model = std::unique_ptr<llama_model, decltype(&llama_model_free)>;
    Model model(embedded ? llama_model_load_from_file_ptr(embedded, mp)
                         : llama_model_load_from_file(path.c_str(), mp), llama_model_free);
    if (aborted(&cancelled)) return {};
    if (!model) throw std::runtime_error("No se pudo abrir el modelo GGUF incluido.");
    trace_asset(trace, "model_loaded", start);

    const llama_vocab *vocab = llama_model_get_vocab(model.get());
    const std::string prompt = wrap_qwen(user_text);
    std::vector<llama_token> tokens(LUNA_CONTEXT_TOKENS - LUNA_OUTPUT_TOKENS);
    const int count = llama_tokenize(vocab, prompt.c_str(), static_cast<int32_t>(prompt.size()),
                                    tokens.data(), static_cast<int32_t>(tokens.size()), false, true);
    if (count <= 0) throw std::runtime_error("El mensaje y el historial superan el contexto GGUF.");
    auto cp = llama_context_default_params();
    cp.n_ctx = LUNA_CONTEXT_TOKENS;
    cp.n_batch = BATCH;
    cp.n_ubatch = BATCH;
    cp.n_threads = cp.n_threads_batch = std::clamp(threads, 1, 2);
    cp.offload_kqv = false;
    cp.abort_callback = aborted;
    cp.abort_callback_data = &cancelled;
    using Ctx = std::unique_ptr<llama_context, decltype(&llama_free)>;
    Ctx ctx(llama_init_from_model(model.get(), cp), llama_free);
    if (aborted(&cancelled)) return {};
    if (!ctx) throw std::runtime_error("No hay memoria para preparar la inferencia GGUF.");
    using Batch = std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)>;
    Batch b(llama_batch_ext_init(ctx.get()), llama_batch_ext_free);
    using Sampler = std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)>;
    Sampler sampler(llama_sampler_chain_init(llama_sampler_chain_default_params()), llama_sampler_free);
    if (!sampler || !b) throw std::runtime_error("No se pudo iniciar el muestreo local.");
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_penalties(llama_vocab_n_tokens(vocab), 48, 1.08f, 0.0f, 0.0f));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_greedy());

    trace_asset(trace, "prefill_started", start, count);
    for (int pos = 0; pos < count; pos += BATCH) {
        if (aborted(&cancelled)) return {};
        const int length = std::min(count - pos, BATCH);
        decode(ctx.get(), b.get(), tokens.data() + pos, length, pos, pos + length == count);
    }
    trace_asset(trace, "prefill_done", start, count);
    int generated = 0;
    std::string output;
    std::array<char, 1024> piece{};
    for (int i = 0; i < LUNA_OUTPUT_TOKENS; ++i) {
        if (aborted(&cancelled)) return {};
        const auto token = llama_sampler_sample(sampler.get(), ctx.get(), -1);
        if (llama_vocab_is_eog(vocab, token)) break;
        const int len = llama_token_to_piece(vocab, token, piece.data(), piece.size(), 0, false);
        if (len < 0 || output.size() + static_cast<size_t>(len) > MAX_OUTPUT_BYTES) break;
        output.append(piece.data(), static_cast<size_t>(len));
        ++generated;
        if (generated % 16 == 0) trace_asset(trace, "decode", start, generated);
        if (i + 1 < LUNA_OUTPUT_TOKENS)
            decode(ctx.get(), b.get(), &token, 1, count + i, true);
    }
    trace_asset(trace, "decode_done", start, generated);
    return output;
}

std::string luna_generate(const std::string &path, const std::string &user_text,
                          int threads, std::atomic_bool &cancelled, bool trace) {
    return generate(path, nullptr, user_text, threads, cancelled, trace);
}

#ifdef __ANDROID__
std::string luna_qa_generate_descriptor(int fd, long long offset, long long length,
                                      const std::string &user_text, int threads, std::atomic_bool &cancelled, bool trace) {
    if (cancelled.load()) return {};
    constexpr long long size = 491400032;
    struct stat status{};
    if (fd < 0 || length != size || offset <= 0 || offset % 64 != 0 ||
        fstat(fd, &status) || !S_ISREG(status.st_mode) ||
        status.st_size < size || offset > status.st_size - size)
        throw std::runtime_error("Descriptor GGUF no valido para la prueba.");
    const int owned = fcntl(fd, F_DUPFD_CLOEXEC, 0);
    if (owned < 0) throw std::runtime_error("No se pudo duplicar el descriptor GGUF.");
    FILE *stream = fdopen(owned, "rb");
    if (!stream) { close(owned); throw std::runtime_error("No se pudo abrir el descriptor GGUF."); }
    const auto closer = [](FILE *in) { fclose(in); };
    std::unique_ptr<FILE, decltype(closer)> file(stream, closer);
    if (fseeko(file.get(), static_cast<off_t>(offset), SEEK_SET))
        throw std::runtime_error("No se pudo elegir la entrada GGUF.");
    return generate("", file.get(), user_text, threads, cancelled, trace);
}
#else
// Host experiment only. It accepts a lab fixture with a separately verified pinned asset.
std::string luna_qa_generate_embedded(const std::string &path, long long offset,
                                    const std::string &user_text, int threads, std::atomic_bool &cancelled) {
    if (cancelled.load()) return {};
    constexpr long long size = 491400032;
    if (offset <= 0 || offset % 32 != 0) throw std::runtime_error("unaligned model slice");
    using File = std::unique_ptr<FILE, decltype(&fclose)>;
    File file(fopen(path.c_str(), "rb"), fclose);
    struct stat status{};
    if (!file || fstat(fileno(file.get()), &status) || !S_ISREG(status.st_mode) ||
        status.st_size < size || offset > status.st_size - size)
        throw std::runtime_error("model slice outside fixture");
    if (fseeko(file.get(), static_cast<off_t>(offset), SEEK_SET))
        throw std::runtime_error("could not select model slice");
    return generate(path, file.get(), user_text, threads, cancelled);
}
#endif
