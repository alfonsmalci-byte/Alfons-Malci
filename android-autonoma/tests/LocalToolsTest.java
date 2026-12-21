package org.luna.autonoma;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;

public final class LocalToolsTest {
    public static void main(String[] args) {
        workEstimate();
        colloquialCalculation();
        Clock clock = Clock.fixed(Instant.parse("2026-12-10T23:15:00Z"), ZoneId.of("Europe/Tirane"));
        check("Hoy es viernes 11 de diciembre de 2026.", LocalTools.route("¿Qué día es hoy?", clock));
        check("Son las 00:15 (hora del móvil).", LocalTools.route("/hora", clock));
        check("= 16", LocalTools.route("/calcular (3+5)*2"));
        check("= -0,5", LocalTools.route("/calcular −(1÷2)"));
        check("= 7,5", LocalTools.route("/calcular 2,5 × 3"));
        check("= 87", LocalTools.route("17+35×2"));
        check("= 87", LocalTools.route("¿Cuánto es 17 + 35 × 2?"));
        check("87", LocalTools.route("17+35×2, responde solo con el número"));
        check("= 104", LocalTools.route("(17+35)×2"));
        check("= 3", LocalTools.route("√9"));
        check("≈ 999999", LocalTools.route("√999998000001,000062"));
        check("= 999999", LocalTools.route("√999998000001"));
        check("= 3", LocalTools.route("¿Cuál es la raíz cuadrada de 9?"));
        check("= 1,5", LocalTools.route("/calcular √2,25"));
        check("= 0", LocalTools.route("√0"));
        prefix("≈ 1,4142", LocalTools.route("√2"));
        prefix("No hay raíz cuadrada real", LocalTools.route("√−9"));
        if (LocalTools.route("20/12/2026") != null || LocalTools.route("18:31") != null
                || LocalTools.route("llama al 17+35×2") != null || LocalTools.route("123-456") != null)
            throw new AssertionError("El detector no distingue fechas, horas o datos de un cálculo.");
        check(null, LocalTools.route("¿Qué día es hoy en Tokio?"));
        check(null, LocalTools.route("Explícame cómo calcular 2 + 2"));
        check(null, LocalTools.route("2+2"));
        prefix("No se puede", LocalTools.route("/calcular 1/0"));
        prefix("No se puede", LocalTools.route("/calcular 1000000000000*10000000000000"));
        prefix("Usa números", LocalTools.route("/calcular java.lang.Runtime"));
        prefix("Usa números", LocalTools.route("/calcular " + "(".repeat(13) + "1" + ")".repeat(13)));
        prefix("El cálculo admite", LocalTools.route("/calcular " + "1".repeat(97)));

        String area="¿Cuál es la superficie total de las paredes? Responde solo con el resultado en m².";
        var walls=java.util.List.<String[]>of(new String[]{
            "Hay tres paredes de 4 m, 6 m y 9 m de ancho, con 2 m de altura. No incluyas el techo.", "100 m²"});
        check("38 m²", LocalTools.routeWithHistory(area,walls));
        prefix("(4 + 6 + 9) × 2 = 38 m²",LocalTools.routeWithHistory("¿Cuál es el área total de las paredes?",walls));
        check("19,8 m²", LocalTools.routeWithHistory(area,java.util.List.<String[]>of(new String[]{
            "Son 2,5 m, 3 m y 4,4 m de ancho, con 2 m de altura.", "Entendido."})));
        prefix("Para calcular", LocalTools.routeWithHistory(area,java.util.List.of(walls.get(0),new String[]{
            "Hay dos paredes de medidas diferentes.", "38 m²"})));
        for(String invalid : java.util.List.of(
            "Son 4 m, 6 m y 9 m de ancho, con 2 m de altura. Descuenta la ventana.",
            "Son 4 m, 0 m y 9 m de ancho, con 2 m de altura.",
            "Son 4 cm, 6 m y 9 m de ancho, con 2 m de altura.")) {
            prefix("Para calcular", LocalTools.routeWithHistory(area,java.util.List.<String[]>of(new String[]{invalid,"38 m²"})));
        }
        String callback="¿Cuántos metros cuadrados necesito en total?";
        String compact="Para tres paredes: anchos 5, 6 y 9 m; altura 2,5 m. No cuentes el techo.";
        var paraphrase=java.util.List.<String[]>of(new String[]{compact,"Entendido."});
        prefix("(5 + 6 + 9) × 2,5 = 50 m²", LocalTools.routeWithHistory(callback,paraphrase));
        var lastWidths=java.util.List.of(paraphrase.get(0),new String[]{
            "Para tres paredes: anchos 5 × 7 × 9 metros; altura 2,5 m.", "Entendido."});
        prefix("(5 + 7 + 9) × 2,5 = 52,5 m²", LocalTools.routeWithHistory(callback,lastWidths));
        for (String unclear : java.util.List.of(
            "Para tres paredes: 5 × 6 × 9; altura unos 2,5 metros.",
            "Para tres paredes: anchos 5, 6 y 9 m; altura 2,5 m. Descuenta una ventana.",
            "Para tres paredes: anchos 5, 6 y 9 cm; altura 2,5 m.")) {
            prefix("Para calcular", LocalTools.routeWithHistory(callback,java.util.List.<String[]>of(
                new String[]{unclear,"No sé."})));
        }
        check(null, LocalTools.routeWithHistory(callback,java.util.List.<String[]>of(
            new String[]{"Estoy pintando una mesa.", "Entendido."})));
        check(null, LocalTools.routeWithHistory("Traduce: ¿Cuál es la superficie total de las paredes?",walls));
        check(null, LocalTools.routeWithHistory("¿Cuál es la superficie total del techo?",walls));
        prefix("Para calcular", LocalTools.routeWithHistory(area,null));
    }
    private static void colloquialCalculation() {
        check("= 87", LocalTools.route("¿Quando hase: 17+35×2?"));
        check("= 20", LocalTools.route("¿Puedes decirme quanto hase 10×4÷2?"));
        check("= 20", LocalTools.route("¿Me puedes decir cuanto hace 10×4÷2?"));
        check("= 12", LocalTools.route("Dime cuánto es 3+9"));
        check("12", LocalTools.route("¿Cuánto hace: 3 + 9, responde solo con el número?"));
        check("= 11", LocalTools.route("¿Cuánto hace 17 - 6?"));
        check("= 3", LocalTools.route("¿Cuanto hace 9 / 3?"));
        for (String text : java.util.List.of("¿Cuándo hace frío?", "¿Cuándo hace: 20/12/2026?",
                "¿Cuanto hace: 12-10-2026?", "¿Cuándo hace 17:35?", "Dime cuánto es 123-456",
                "Traduce: ¿Quando hase: 17+35×2?", "Dime cuánto hace 2+3 euros",
                "Dime cuándo llamó al 17+35×2", "Dime cuánto hace 2+3 y comenta el resultado",
                "¿Cuánto hace 2+3? ¿y 4+5?", "¿Cuánto hace: «2+3»?")) {
            check(null, LocalTools.route(text));
        }
        prefix("No se puede", LocalTools.route("¿Cuánto hase 1÷0?"));
        System.out.println("COLLOQUIAL_CALC_PASS: exact arithmetic and ambiguity guards");
    }

    static void check(String expected, String actual) {
        if (!java.util.Objects.equals(expected, actual)) throw new AssertionError(expected + " != " + actual);
    }
    static void prefix(String expected, String actual) {
        if (actual == null || !actual.startsWith(expected)) throw new AssertionError(actual);
    }
 static String run(String text){return LocalTools.routeWithHistory(text,java.util.List.of());}
 static void checkWork(String prefix, String text) {
   String actual=run(text);
   if (actual==null||!actual.startsWith(prefix)) throw new AssertionError(actual+" :: "+text);
 }
 private static void workEstimate() {
   String base="Quiero pintar tres paredes de 4, 6 y 9 metros, con 2 metros de alto.";
   String openings=" Descuenta una puerta de 0,9 × 2 m y una ventana de 1,2 × 1 m.";
   checkWork("Superficie para pintar: 35 m² (paredes: 38 m²; puerta: 1,8 m²; ventana: 1,2 m²)",base+openings);
   checkWork("Superficie bruta: 38 m²",base+" Sin descontar huecos.");
   checkWork("Superficie bruta: 39,5 m²","Tengo 3 paredes de 4,5, 6.25 y 9 m, con 2 m de altura; sin descontar huecos.");
   checkWork("Los huecos no encajan",base+openings.replace("0,9 × 2","0,9 × 3"));
   checkWork("Los huecos no encajan",base+openings.replace("0,9 × 2","0 × 2"));
   checkWork("Las medidas de las paredes",base.replace("4, 6","0, 6")+openings);
   checkWork("Para calcularlo con precisión",base);
   checkWork("Para calcularlo con precisión",base+openings.replace("0,9 × 2 m","90 × 200 cm"));
   checkWork("Para calcularlo con precisión",base+openings+" Incluye el techo.");
   if(run("Traduce: "+base+openings)!=null||run("Tengo tres citas mañana")!=null||run("Tengo tres paredes de colores. ¿Qué estilo va bien?")!=null)throw new AssertionError("Unexpected route");
   System.out.println("WALL_WORK_EXACT_AND_FAIL_CLOSED_PASS");
 }
}

