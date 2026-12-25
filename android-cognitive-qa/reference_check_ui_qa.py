"""Actual Android15 UI of local explicit-record verification. Only synthetic history."""
import json,pathlib,sys
from core_rehearsal import APP,adb,installed_activity,offline,read_history,restart
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise
REPORT="Texto de referencia: Informe de prueba: La caja N17 contiene 6 litros. La caja R22 contiene 9 litros. No se registra el peso. Segun el texto, "
OTHER="Texto de referencia: El envio T4 cuesta 7,25 euros. El envio U5 cuesta 8 euros. El envio T4 tarda 12 minutos. Segun este texto, "
CASES=[
    ("unsupported_window","Texto de referencia: El vapor de agua se condensa sobre una superficie al enfriarse hasta su punto de rocio. No necesita alcanzar 100 grados Celsius. Segun este texto, Es cierto que una ventana fria debe alcanzar 100 grados Celsius para empanarse? Explica por que.", "No puedo verificar","No necesita alcanzar 100 grados Celsius."),
    ("false_claim",REPORT+"Es cierto que la caja N17 contiene 9 litros? Explica tu respuesta.","No, el texto contradice","La caja N17 contiene 6 litros."),
    ("true_claim",REPORT+"Es cierto que la caja R22 contiene 9 litros? Explica tu respuesta.","Sí, coincide","La caja R22 contiene 9 litros."),
    ("missing_field",REPORT+"Cuanto pesa la caja N17? Si el dato no aparece, dilo.","El texto no proporciona","No se registra el peso."),
    ("new_field",OTHER+"Es cierto que el envio T4 cuesta 7.25 euros?","Sí, coincide","El envio T4 cuesta 7,25 euros."),
    ("new_time",OTHER+"Es cierto que el envio T4 tarda 13 minutos?","No, el texto contradice","El envio T4 tarda 12 minutos."),
    ("ambiguous","Texto de referencia: La caja N17 contiene 6 litros. La caja N17 contiene 9 litros. Segun el texto, Es cierto que la caja N17 contiene 9 litros?","No puedo verificar","Texto aportado"),
    ("different_unit",REPORT+"Es cierto que la caja N17 contiene 6000 mililitros?","No puedo verificar","Texto aportado"),
]
def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    for tag,prompt,prefix,quote in CASES:
        rows,reply=exercise(tag,prompt,False)
        assert reply is not None and reply.startswith(prefix) and quote in reply,(tag,reply)
        assert "No he comprobado su veracidad fuera del texto." in reply,(tag,reply)
        restart(activity);assert read_history()==rows
    rows,reply=exercise("calc_after","calcula 6+7",False)
    assert reply is not None and "13" in reply
    restart(activity);assert read_history()==rows
    guest();offline()
    print("LUNA_REFERENCE_CHECK_UI_9_PASS",flush=True)
if __name__=="__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
