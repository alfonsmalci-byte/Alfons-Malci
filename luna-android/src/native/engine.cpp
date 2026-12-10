#include "llama.h"
#include <jni.h>
#include <algorithm>
#include <atomic>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
std::atomic_bool canceled{false};
std::mutex engine;
std::once_flag initialized;

std::string bytes(JNIEnv *env, jbyteArray value) {
    std::string result(env->GetArrayLength(value), '\0');
    env->GetByteArrayRegion(value, 0, result.size(), reinterpret_cast<jbyte *>(result.data()));
    return result;
}

std::string generate(const std::string &path, const std::string &history,
                     const std::string &input, int threads, int max_tokens) {
    std::lock_guard<std::mutex> lock(engine);
    std::call_once(initialized, llama_backend_init);
    auto options = llama_model_default_params();
    options.n_gpu_layers = 0;
    options.use_mmap = true;
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model(
        llama_model_load_from_file(path.c_str(), options), llama_model_free);
    if (!model) throw std::runtime_error("llama.cpp no pudo abrir el modelo GGUF.");
    auto config = llama_context_default_params();
    config.n_ctx = 2048;
    config.n_batch = 128;
    config.n_ubatch = 128;
    config.n_threads = threads;
    config.n_threads_batch = threads;
    config.abort_callback = [](void *) { return canceled.load(); };
    std::unique_ptr<llama_context, decltype(&llama_free)> context(
        llama_init_from_model(model.get(), config), llama_free);
    if (!context) throw std::runtime_error("Memoria insuficiente para iniciar el modelo.");

    const auto *vocab = llama_model_get_vocab(model.get());
    std::string system = "Eres Luna, una asistente local. Responde en el idioma del usuario. "
        "Usa el contexto solo cuando sea pertinente. Si no sabes algo, indícalo.";
    const std::string user = history.empty() ? input : "Contexto local:\n" + history + "\n\nSolicitud:\n" + input;
    llama_chat_message messages[] = {{"system", system.c_str()}, {"user", user.c_str()}};
    const char *chat_template = llama_model_chat_template(model.get(), nullptr);
    int size = llama_chat_apply_template(chat_template, messages, 2, true, nullptr, 0);
    if (size <= 0) throw std::runtime_error("Plantilla de chat GGUF incompatible.");
    std::vector<char> prompt(size + 1);
    llama_chat_apply_template(chat_template, messages, 2, true, prompt.data(), prompt.size());
    std::vector<llama_token> tokens(config.n_ctx);
    int length = llama_tokenize(vocab, prompt.data(), size, tokens.data(), tokens.size(), true, true);
    if (length <= 0 || length + max_tokens > static_cast<int>(config.n_ctx)) {
        throw std::runtime_error("El contexto excede el límite. Acorta el mensaje o el documento.");
    }
    for (int offset = 0; offset < length; offset += config.n_batch) {
        if (canceled) return {};
        const int count = std::min<int>(config.n_batch, length - offset);
        if (llama_decode(context.get(), llama_batch_get_one(tokens.data() + offset, count)) != 0) {
            if (canceled) return {};
            throw std::runtime_error("Error procesando el contexto local.");
        }
    }

    std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)> sampler(
        llama_sampler_chain_init(llama_sampler_chain_default_params()), llama_sampler_free);
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_k(32));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_p(0.9f, 1));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_temp(0.65f));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_dist(LLAMA_DEFAULT_SEED));
    std::string result;
    for (int i = 0; i < max_tokens && !canceled; ++i) {
        auto token = llama_sampler_sample(sampler.get(), context.get(), -1);
        if (llama_vocab_is_eog(vocab, token)) break;
        char piece[512];
        const int count = llama_token_to_piece(vocab, token, piece, sizeof(piece), 0, false);
        if (count > 0) result.append(piece, count);
        if (llama_decode(context.get(), llama_batch_get_one(&token, 1)) != 0 && !canceled) {
            throw std::runtime_error("Error generando la respuesta local.");
        }
    }
    return result;
}
}

extern "C" JNIEXPORT void JNICALL Java_org_alfonsmalci_luna_Engine_cancel(
    JNIEnv *, jclass, jboolean value) {
    canceled = value;
}

extern "C" JNIEXPORT jbyteArray JNICALL Java_org_alfonsmalci_luna_Engine_generate(
    JNIEnv *env, jclass, jbyteArray path, jbyteArray history, jbyteArray input,
    jint threads, jint max_tokens) {
    try {
        const auto result = generate(bytes(env, path), bytes(env, history), bytes(env, input), threads, max_tokens);
        auto output = env->NewByteArray(result.size());
        if (output) env->SetByteArrayRegion(output, 0, result.size(), reinterpret_cast<const jbyte *>(result.data()));
        return output;
    } catch (const std::exception &error) {
        env->ThrowNew(env->FindClass("java/io/IOException"), error.what());
        return nullptr;
    }
}
