#!/usr/bin/env python3
"""Inject fixed numeric/boolean diagnostics in the disposable Android CI checkout."""
import pathlib
import sys


def instrument(text):
    if '"LunaQaRetry"' in text:
        raise ValueError("Trace already present in source")
    edits = (
        (
            "                } catch(EmptyAnswer empty) {\n",
            '                    android.util.Log.i("LunaQaRetry", "empty=1");\n',
        ),
        (
            "                   response=clean(local.respond(retry));\n",
            """                   android.util.Log.i("LunaQaRetry", "guard=1"
                       + " context=" + echoesContext(response)
                       + " repeat=" + repeated(user,response,recent)
                       + " loop=" + loop + " copy=" + copy + " generic=" + generic
                       + " recent=" + (recent == null ? 0 : recent.size())
                       + " retained=" + (correctionHistory == null ? 0 : correctionHistory.size())
                       + " chars=" + retry.length() + " narrative=" + (narrative != null));
""",
        ),
    )
    for match, marker in edits:
        if text.count(match) != 1:
            raise ValueError("Unexpected LunaBrain source for disposable trace")
        text = text.replace(match, match + marker) if "catch" in match else text.replace(match, marker + match)
    return text


def instrument_native(text):
    marker = '    if (count <= 0) throw std::runtime_error("El mensaje y el historial superan el contexto GGUF.");\n'
    if text.count(marker) != 1 or '"LunaQaRetry"' in text:
        raise ValueError("Unexpected native source for disposable trace")
    action = '''#ifdef __ANDROID__
    // Only the isolated fixture uses these fixed words. Never log the prompt.
    __android_log_print(ANDROID_LOG_INFO, "LunaQaRetry",
                        "native=1 name=%d color=%d object=%d setting=%d input_tokens=%d",
                        int(prompt.find("Elira") != std::string::npos),
                        int(prompt.find("azul") != std::string::npos),
                        int(prompt.find("linterna") != std::string::npos),
                        int(prompt.find("rio") != std::string::npos), count);
#endif
'''
    text = text.replace(marker, marker + action)
    for phase, tokens in (("prefill_done", "count"), ("decode_done", "generated")):
        checkpoint = f'    trace_asset(trace, "{phase}", start, {tokens});\n'
        if text.count(checkpoint) != 1:
            raise ValueError("Unexpected native generation checkpoint in disposable trace")
        event = f'''#ifdef __ANDROID__
    __android_log_print(ANDROID_LOG_INFO, "LunaQaRetry", "phase={phase} elapsed_ms=%lld tokens=%d",
                        static_cast<long long>(
                            std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - start).count()),
                        {tokens});
#endif
'''
        text = text.replace(checkpoint, checkpoint + event)
    return text


if __name__ == "__main__":
    java, cpp = (pathlib.Path(arg) for arg in sys.argv[1:])
    java_text = instrument(java.read_text(encoding="utf-8"))
    cpp_text = instrument_native(cpp.read_text(encoding="utf-8"))
    java.write_text(java_text, encoding="utf-8")
    cpp.write_text(cpp_text, encoding="utf-8")
