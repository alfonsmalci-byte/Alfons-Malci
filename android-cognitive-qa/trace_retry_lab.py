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
                       + " chars=" + retry.length());
""",
        ),
    )
    for match, marker in edits:
        if text.count(match) != 1:
            raise ValueError("Unexpected LunaBrain source for disposable trace")
        text = text.replace(match, match + marker) if "catch" in match else text.replace(match, marker + match)
    return text


if __name__ == "__main__":
    path = pathlib.Path(sys.argv[1])
    path.write_text(instrument(path.read_text(encoding="utf-8")), encoding="utf-8")
