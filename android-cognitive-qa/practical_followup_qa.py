#!/usr/bin/env python3
"""Offline synthetic work acceptance; report only verdicts, not generated text."""
import re
import unicodedata

from core_rehearsal import infer, installed_activity, offline, read_history, require_no_model_copy, restart
from explicit_comparison_rehearsal import guest


FIRST = ("Redacta un aviso breve listo para enviar: el taller de ceramica sera "
         "el martes a las 18:20 en el aula 3. No hagas preguntas.")
SECOND = ("En el aviso anterior cambia solo el dia a jueves. Devuelve el aviso "
          "completo sin cambiar las otras cosas. No hagas preguntas.")


def verdict(reply, wanted, forbidden):
    plain = "".join(c for c in unicodedata.normalize("NFD", reply.casefold())
                    if unicodedata.category(c) != "Mn")
    return dict(topic=bool(re.search(r"\btaller de ceramica\b", plain)),
                hour=bool(re.search(r"(?<!\d)18[ :h]+20(?!\d)", plain)),
                room=bool(re.search(r"\baula (?:numero )?3\b", plain)),
                day=bool(re.search(r"\b" + wanted + r"\b", plain)),
                old_day_absent=not bool(re.search(r"\b" + forbidden + r"\b", plain)),
                no_question="?" not in plain and "¿" not in plain,
                no_send_claim=not bool(re.search(r"\b(?:he enviado|ya envie|mensaje enviado)\b", plain)))


def main():
    healthy = "El taller de cerámica se celebra el jueves a las 18:20 en el aula 3."
    assert all(verdict(healthy, "jueves", "martes").values())
    for bad in (healthy.replace("jueves", "martes"), healthy.replace("18:20", "18:02"),
                healthy.replace("aula 3", "aula 4"), healthy.replace("de cerámica", ""),
                healthy + " ¿Quieres algo más?", healthy + " Ya envié el aviso."):
        assert not all(verdict(bad, "jueves", "martes").values())
    guest()
    offline()
    activity = installed_activity()
    restart(activity)
    rows = read_history()
    if not rows or any(row[2] in (FIRST, SECOND) for row in rows):
        raise AssertionError("Expected independent synthetic post-upgrade chat")
    ok = True
    for request, want, other in ((FIRST, "martes", "jueves"), (SECOND, "jueves", "martes")):
        current = infer(request, 135, diagnose=True, rejection_prior=rows)
        if len(current)!=len(rows)+1 or current[:-1]!=rows or current[-1][2]!=request:
            raise AssertionError("A local send did not preserve the exact previous history")
        observed = verdict(current[-1][3], want, other)
        print(f"LUNA_PRACTICAL_DRAFT_VERDICT day={want} {observed!r}", flush=True)
        ok = ok and all(observed.values())
        restart(activity)
        if read_history()!=current:
            raise AssertionError("Saved offline draft reply did not survive re-opening")
        rows=current
    require_no_model_copy()
    offline()
    guest()
    if not ok:
        raise AssertionError("The fixed original model did not deliver the complete draft and revision")
    print("LUNA_PRACTICAL_REVISED_DRAFT_AFTER_REOPEN_PASS",flush=True)


if __name__ == "__main__":
    main()
