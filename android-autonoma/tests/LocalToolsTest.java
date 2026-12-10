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
    }
    static void check(String expected, String actual) {
        if (!java.util.Objects.equals(expected, actual)) throw new AssertionError(expected + " != " + actual);
    }
    static void prefix(String expected, String actual) {
        if (actual == null || !actual.startsWith(expected)) throw new AssertionError(actual);
    }
}
