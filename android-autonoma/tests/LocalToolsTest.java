package org.luna.autonoma;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;

public final class LocalToolsTest {
    public static void main(String[] args) {
        Clock clock = Clock.fixed(Instant.parse("2026-12-10T23:15:00Z"), ZoneId.of("Europe/Tirane"));
        check("Hoy es viernes 11 de diciembre de 2026.", LocalTools.route("¿Qué día es hoy?", clock));
        check("Son las 00:15 (hora del móvil).", LocalTools.route("/hora", clock));
        check("= 16", LocalTools.route("/calcular (3+5)*2"));
        check("= -0,5", LocalTools.route("/calcular −(1÷2)"));
        check("= 7,5", LocalTools.route("/calcular 2,5 × 3"));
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
    static void check(String expected, String actual) {
        if (!java.util.Objects.equals(expected, actual)) throw new AssertionError(expected + " != " + actual);
    }
    static void prefix(String expected, String actual) {
        if (actual == null || !actual.startsWith(expected)) throw new AssertionError(actual);
    }
}
