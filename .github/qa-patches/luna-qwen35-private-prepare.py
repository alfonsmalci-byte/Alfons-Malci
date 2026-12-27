"""Disposable text-only Qwen3.5 lab overlay. Never apply to production or package weights."""
import hashlib,pathlib,sys
def sha(data): return hashlib.sha256(data).hexdigest()
JAVA_BEFORE="d284e92b636ca3b1c02256ab32874d1db7438dd2013ba410d77332af7128eafa"
CPP_BEFORE="5bb96ac5cf09f52510acb4b3eaa857f6e8e128343fa4571ec5cf82cf7b0121c5"
def apply(raw,pairs):
    s=raw.decode("utf-8")
    for a,b in pairs:
        assert s.count(a)==1,(a[:120],s.count(a))
        s=s.replace(a,b,1)
    inverse=s
    for a,b in reversed(pairs):
        assert inverse.count(b)==1,(b[:120],inverse.count(b))
        inverse=inverse.replace(b,a,1)
    assert inverse.encode("utf-8")==raw
    return s.encode("utf-8")
def java(raw):
    assert sha(raw)==JAVA_BEFORE
    s=raw.decode("utf-8")
    start=s.index("    boolean available() {")
    end=s.index("    private static boolean transfer(",start)
    previous=s[start:end]
    replacement='''    // QA only: a fixed file in this disposable emulator's app-private directory.
    // No model in APK, import URI, download, or external path is accepted.
    private File exactLabFile() throws IOException {
        if (!BuildConfig.LUNA_COGNITIVE || !Arrays.asList(Build.SUPPORTED_64_BIT_ABIS).contains("x86_64"))
            throw new IOException("QA text-only lab requires the x86_64 emulator variant.");
        File root = new File(context.getFilesDir(), "luna-gguf");
        File destination = new File(root, NAME);
        try {
            android.system.StructStat directory=android.system.Os.lstat(root.getAbsolutePath());
            if(!android.system.OsConstants.S_ISDIR(directory.st_mode)
                    || directory.st_uid!=android.os.Process.myUid() || (directory.st_mode&077)!=0)
                throw new IOException("QA lab directory is not private.");
            if(!destination.getCanonicalFile().getParentFile().equals(root.getCanonicalFile()))
                throw new IOException("QA model path is not private.");
            android.system.StructStat state=android.system.Os.lstat(destination.getAbsolutePath());
            if(!android.system.OsConstants.S_ISREG(state.st_mode) || state.st_nlink!=1
                    || state.st_uid!=android.os.Process.myUid() || (state.st_mode&077)!=0
                    || (state.st_mode&0222)!=0 || state.st_size!=MODEL_BYTES)
                throw new IOException("QA candidate must be one immutable private regular file of the pinned size.");
            return destination;
        }catch(android.system.ErrnoException invalid){throw new IOException("QA private candidate unavailable.",invalid);}
    }

    boolean available() {
        try {exactLabFile();return true;}catch(IOException|RuntimeException absent){return false;}
    }

    File materialize(Runnable checkCancelled) throws IOException {
        File destination=exactLabFile();
        try {
            android.system.StructStat before=android.system.Os.lstat(destination.getAbsolutePath());
            try(InputStream existing=Files.newInputStream(destination.toPath(), java.nio.file.LinkOption.NOFOLLOW_LINKS)){
                if(!transfer(existing,null,checkCancelled))
                    throw new IOException("QA candidate SHA-256 mismatch; no inference.");
            }
            checkCancelled.run();
            if(!destination.equals(exactLabFile()))throw new IOException("QA model path changed.");
            android.system.StructStat after=android.system.Os.lstat(destination.getAbsolutePath());
            if(before.st_dev!=after.st_dev || before.st_ino!=after.st_ino || before.st_size!=after.st_size
                    || before.st_mtime!=after.st_mtime || before.st_ctime!=after.st_ctime)
                throw new IOException("QA candidate changed during checksum.");
            return destination;
        }catch(android.system.ErrnoException invalid){throw new IOException("QA candidate changed.",invalid);}
    }

'''
    pairs=[
        ("static final long MODEL_BYTES = 491400032L;", "static final long MODEL_BYTES = 563036064L;"),
        ('static final String MODEL_LABEL = "Qwen2.5 0.5B · GGUF Q4_K_M";','static final String MODEL_LABEL = "Qwen3.5 0.8B · GGUF Q4_0 · QA only";'),
        ('private static final String NAME = "qwen2.5-q4_k_m-74a4da8c.gguf";','private static final String NAME = "qwen35-q4_0-57d19977.gguf";'),
        ("74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db","57d1997790d1744fba5b40a7317df71ea5e2acee28c47e78f0cce39c0703f8cf"),
        (previous,replacement),
        ('        return (BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_QA)\n            || (!BuildConfig.DEBUG && BuildConfig.LUNA_DIRECT_ASSET_RELEASE_CANDIDATE);','        return false; // QA file-only; no candidate asset route.'),
        ('return inferFile(model, prompt, threads, flag, false);','return inferFile(model, prompt, threads, flag, true); // QA timing only; no prompt/output logging.')
    ]
    return apply(raw,pairs)
def cpp(raw):
    assert sha(raw)==CPP_BEFORE
    pairs=[
        ('#include <vector>','#include <vector>\n#include <utility>'),
        ('// Escape the pinned Qwen2.5 control-token syntax after filtering NUL,','// QA only: pinned Qwen3.5 text-only token syntax after filtering NUL,'),
        ('const std::array<std::string, 6> tags{"<tool_call>", "</tool_call>", "<tools>", "</tools>", "<tool_response>", "</tool_response>"};',
         'const std::array<std::string, 12> tags{"<tool_call>", "</tool_call>", "<tools>", "</tools>", "<tool_response>", "</tool_response>", "<think>", "</think>", "<tts_pad>", "<tts_text_bos>", "<tts_text_eod>", "<tts_text_bos_single>"};'),
        ('    return "<|im_start|>system\\nEres Luna, una asistente local. Responde a la solicitud con claridad. "\n',
         '    const auto begin = safe.find_first_not_of(" \\t\\r\\n\\f\\v");\n    const auto end = safe.find_last_not_of(" \\t\\r\\n\\f\\v");\n    safe = begin == std::string::npos ? std::string{} : safe.substr(begin, end - begin + 1);\n    return "<|im_start|>system\\nEres Luna, una asistente local. Responde a la solicitud con claridad. "\n'),
        ('           "<|im_end|>\\n<|im_start|>assistant\\n";','           "<|im_end|>\\n<|im_start|>assistant\\n<think>\\n\\n</think>\\n\\n";'),
        ('    const std::string prompt = wrap_qwen(user_text);',
         '''    // Verify that the runtime tokenizer recognizes the exact pinned control IDs.
    const std::array<std::pair<std::string, llama_token>, 4> expected{{
        {"<|im_start|>", 248045}, {"<|im_end|>", 248046}, {"<think>", 248068}, {"</think>", 248069}}};
    if (llama_vocab_eos(vocab) != 248046)
        throw std::runtime_error("QA Qwen3.5 tokenizer EOS mismatch.");
    for (const auto &entry : expected) {
        std::array<llama_token,4> found{};
        const int n = llama_tokenize(vocab, entry.first.c_str(), static_cast<int32_t>(entry.first.size()),
                                    found.data(), static_cast<int32_t>(found.size()), false, true);
        if (n != 1 || found[0] != entry.second)
            throw std::runtime_error("QA Qwen3.5 control token mismatch.");
    }
    const std::string prompt = wrap_qwen(user_text);'''),
        ('            trace_asset(trace, "decode_done", start, generated);\n            return output;',
         '''            // A non-thinking text reply must never commit a generated tool or reasoning tag.
            const std::array<std::string, 17> forbidden{"<|", "<tool_call>", "</tool_call>", "<tools>", "</tools>",
                "<tool_response>", "</tool_response>", "<think>", "</think>", "<tts_pad>", "<tts_text_bos>",
                "<tts_text_eod>", "<tts_text_bos_single>", "<function=", "</function>", "<parameter=", "</parameter>"};
            if (std::any_of(forbidden.begin(), forbidden.end(), [&](const std::string &tag) {
                    return output.find(tag) != std::string::npos; }))
                throw luna_incomplete_error("El modelo devolvió etiquetas de control. Conservé tu borrador.");
            trace_asset(trace, "decode_done", start, generated);
            return output;'''),
        ('        const int len = llama_token_to_piece(vocab, token, piece.data(), piece.size(), 0, false);',
         '''        // Added tokens include non-special <think> and tool tags. Fail closed
        // before token_to_piece can omit a special token from a saved reply.
        if (token >= 248044 && token <= 248076)
            throw luna_incomplete_error("El modelo devolvió una etiqueta de control. Conservé tu borrador.");
        const int len = llama_token_to_piece(vocab, token, piece.data(), piece.size(), 0, false);''')
    ]
    return apply(raw,pairs)
def main():
    project=pathlib.Path(sys.argv[1]).resolve();assert project.name=="qwen35-private-lab"
    j=project/"app/src/main/java/org/luna/autonoma/BundledGguf.java"
    c=project/"app/src/main/cpp/luna_gguf.cpp"
    for p,fn in [(j,java),(c,cpp)]:
        out=fn(p.read_bytes());p.write_bytes(out);print("LUNA_QWEN35_LAB_OVERLAY",p.name,sha(out))
if __name__=="__main__":main()
