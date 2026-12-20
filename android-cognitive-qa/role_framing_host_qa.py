#!/usr/bin/env python3
"""Compare retry text and role framing with the pinned model, in a disposable Linux build."""
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

JAVA = r"""
package org.luna.autonoma;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collections;
public final class RoleQaInputs {
    private static void write(Path path, String content) throws Exception {
        Files.writeString(path, content, StandardCharsets.UTF_8);
    }
    private static void fixture(Path dir, String id, String previous, String answer, String next) throws Exception {
        var history = Collections.singletonList(new String[]{previous, answer});
        String flat = LunaContext.narrativeRetry(next, answer, history);
        if (flat == null) throw new IllegalStateException("Fixture did not enter narrative retry");
        write(dir.resolve(id + ".flat"), flat);
        for (String part : new String[]{previous, answer, next})
            if (part.contains("\n") || part.contains("<") || part.contains("\0"))
                throw new IllegalStateException("Invalid fixed fixture");
        write(dir.resolve(id + ".roles"), "QA_ROLE_FIXTURE_ONLY\n" + previous + "\n" + answer + "\n" + next);
    }
    public static void main(String[] args) throws Exception {
        Path dir = Path.of(args[0]);
        fixture(dir,"river",
            "Escribe una frase sobre una niña llamada Elira que lleva una linterna azul.",
            "Elira encendió su linterna azul y salió al jardín.",
            "Continúa esa historia con una frase nueva. Conserva el nombre y el color y pon la escena junto al río.");
        fixture(dir,"snow",
            "Escribe una frase sobre Nara y una brújula roja en un patio.",
            "Nara guardó la brújula roja al cruzar el patio.",
            "Sigue con esa escena: Nara descubre huellas en la nieve. Conserva su brújula y describe lo que descubre.");
    }
}
"""

# This parsing seam exists only in the temporary host copy, never Android.
ROLE_FIXTURE = r"""
    const std::string qa_tag = "QA_ROLE_FIXTURE_ONLY\n";
    if (input.compare(0, qa_tag.size(), qa_tag) == 0) {
        const auto first = input.find('\n', qa_tag.size());
        const auto second = first == std::string::npos ? first : input.find('\n', first + 1);
        if (first == std::string::npos || second == std::string::npos
                || input.find('\n', second + 1) != std::string::npos || input.find('<') != std::string::npos
                || input.find('\0') != std::string::npos) throw std::runtime_error("Bad synthetic role fixture");
        const auto previous = input.substr(qa_tag.size(), first - qa_tag.size());
        const auto answer = input.substr(first + 1, second - first - 1);
        const auto next = std::string(u8"Escribe lo que sucede después, sin volver a contar lo anterior. "
                                      u8"Mantén los detalles pedidos. Escribe solo la continuación.\n")
                          + input.substr(second + 1);
        return "<|im_start|>system\nEres Luna, una asistente local. Responde a la solicitud con claridad. "
               "No inventes acciones ni fuentes.<|im_end|>\n<|im_start|>user\n" + previous
            + "<|im_end|>\n<|im_start|>assistant\n" + answer
            + "<|im_end|>\n<|im_start|>user\n" + next + "<|im_end|>\n<|im_start|>assistant\n";
    }
"""

HOST_MAIN = r"""
int main(int argc, char **argv) {
    if ((argc != 2 && argc != 3) || !no_network()) return 2;
    if (socket(AF_INET, SOCK_STREAM, 0) != -1 || errno != EPERM) return 7;
    const std::string prompt{std::istreambuf_iterator<char>(std::cin), std::istreambuf_iterator<char>()};
    std::atomic_bool cancelled{false};
    std::string reply;
    if (argc == 3) {
        const auto plain = luna_generate(argv[1], prompt, 2, cancelled);
        // Keep the exact same prompt and non-thinking suffix in the FILE* path.
        reply = luna_qa_generate_embedded(argv[2], 64, prompt, 2, cancelled);
        if (plain.empty() || reply.empty()) return 5;
        std::cout << "LUNA_HOST_ASSET_PARITY same=" << (plain == reply ? 1 : 0)
                  << " raw_bytes=" << plain.size() << " slice_bytes=" << reply.size() << "\n";
        return plain == reply ? 0 : 6;
    }
    reply = luna_generate(argv[1], prompt, 2, cancelled);
    if (reply.empty()) return 5;
    std::cout << reply;
}
"""


def replace_once(text, anchor, substitute):
    if text.count(anchor) != 1:
        raise ValueError("Pinned QA anchor changed")
    return text.replace(anchor, substitute)


def prepare(app, work):
    java_dir = app / "app/src/main/java/org/luna/autonoma"
    java = work / "RoleQaInputs.java"
    java.write_text(JAVA, encoding="utf-8")
    subprocess.run(["javac", "-d", str(work), str(java_dir / "LunaContext.java"), str(java)], check=True)
    subprocess.run(["java", "-cp", str(work), "org.luna.autonoma.RoleQaInputs", str(work)], check=True)
    vendor = work / "cpp"
    vendor.mkdir()
    original = app / "app/src/main/cpp"
    for name in ("CMakeLists.txt", "luna_gguf.hpp"):
        (vendor / name).write_bytes((original / name).read_bytes())
    anchor = "std::string wrap_qwen(const std::string &input) {\n"
    cpp = replace_once((original / "luna_gguf.cpp").read_text(), anchor, anchor + ROLE_FIXTURE)
    token_input = "    const std::string prompt = wrap_qwen(user_text);"
    cpp = replace_once(cpp, token_input, r'''    unsigned qa_seed = 0;
    std::string qa_content = user_text;
    const std::string qa_qwen3_prefix = "QA_QWEN3_NOTHINK\n";
    const bool qa_qwen3 = qa_content.compare(0, qa_qwen3_prefix.size(), qa_qwen3_prefix) == 0;
    if (qa_qwen3) qa_content.erase(0, qa_qwen3_prefix.size());
    const std::string qa_a = "QA_VARIANT_SAMPLE7\n", qa_b = "QA_VARIANT_SAMPLE31\n";
    if (qa_content.compare(0, qa_a.size(), qa_a) == 0) {
        qa_seed = 7; qa_content.erase(0, qa_a.size());
    } else if (qa_content.compare(0, qa_b.size(), qa_b) == 0) {
        qa_seed = 31; qa_content.erase(0, qa_b.size());
    }
    // Mirrors the upstream generation suffix when enable_thinking=false.
    const std::string prompt = wrap_qwen(qa_content) + (qa_qwen3 ? "<think>\n\n</think>\n\n" : "");''')
    old = "    llama_sampler_chain_add(sampler.get(), llama_sampler_init_greedy());"
    cpp = replace_once(cpp, old, r'''    if (qa_seed) {
        llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_k(12));
        llama_sampler_chain_add(sampler.get(), llama_sampler_init_temp(0.55f));
        llama_sampler_chain_add(sampler.get(), llama_sampler_init_dist(qa_seed));
    } else {
        llama_sampler_chain_add(sampler.get(), llama_sampler_init_greedy());
    }''')
    # Only the host FILE* path changes size in this parity-only build.
    descriptor_size = "    constexpr long long size = 491400032;"
    if cpp.count(descriptor_size) != 2:
        raise ValueError("Unexpected pair of native byte-length pins")
    host = cpp.index("std::string luna_qa_generate_embedded(")
    cpp = cpp[:host] + replace_once(cpp[host:], descriptor_size,
                                  "    constexpr long long size = 396705472;")
    (vendor / "luna_gguf.cpp").write_text(cpp, encoding="utf-8")
    smoke_source = (original / "luna_gguf_smoke.cpp").read_text()
    anchor = "int main(int argc, char **argv) {"
    if smoke_source.count(anchor) != 1:
        raise ValueError("Unexpected host smoke entry point")
    smoke = "#include <iterator>\n" + smoke_source.split(anchor, 1)[0] + HOST_MAIN
    (vendor / "luna_gguf_smoke.cpp").write_text(smoke, encoding="utf-8")


def fold(text):
    return "".join(ch for ch in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(ch))


def evaluate(case, reply, old, question):
    normalized = fold(reply)
    words = set(re.findall(r"\w+", normalized))
    facts, pattern = {
        "river": ({"elira", "azul", "rio"}, r"\b(?:junto al|al lado del|orilla del|hasta el|cruzo el|atraveso el|en el) rio\b"),
        "snow": ({"nara", "brujula", "huellas", "nieve"}, r"\b(?:vio|descubrio|encontro|observo|noto|diviso)\b"),
    }[case]
    norm_words = lambda value: re.findall(r"\w+", fold(value))
    return {
        "facts": facts <= words,
        "distinct_from_scene_and_request": norm_words(reply) not in [norm_words(old), norm_words(question)],
        "scene_or_action": bool(re.search(pattern, normalized)),
        "not_a_role_or_reference_header": not normalized.lstrip().startswith(
            ("usuario:", "luna:", "peticion anterior", "ultima escena", "peticion actual", "<|")),
    }


def run(work, engine, gguf):
    scores = {}
    for case in ("river", "snow"):
        _, _, old, question = (work / f"{case}.roles").read_text().splitlines()
        for style in ("flat", "roles"):
            completed = subprocess.run([str(engine), str(gguf)],
                                       input=(work / f"{case}.{style}").read_text(),
                                       capture_output=True, text=True, check=True, timeout=60)
            score = evaluate(case, completed.stdout, old, question)
            scores[(case, style)] = all(score.values())
            print(f"LUNA_HOST_ROLE_FIXTURE {case} {style} {json.dumps(score)}", flush=True)
    print("LUNA_HOST_ROLE_COMPARISON",
          f"flat={sum(ok for (_, style), ok in scores.items() if style == 'flat')}/2",
          f"roles={sum(ok for (_, style), ok in scores.items() if style == 'roles')}/2",
          "scope=synthetic_linux_only", flush=True)


if __name__ == "__main__":
    mode, raw_work, *args = sys.argv[1:]
    work = pathlib.Path(raw_work).resolve(strict=True)
    if mode == "prepare":
        prepare(pathlib.Path(args[0]).resolve(strict=True), work)
    elif mode == "run":
        run(work, *(pathlib.Path(x).resolve(strict=True) for x in args))
    else:
        raise SystemExit("Unknown host QA mode")
