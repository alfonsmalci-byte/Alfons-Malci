package org.luna.autonoma;

import java.util.List;

public final class GroundedComparisonChatTest {
    private static void has(String text, String expected) {
        if (!text.contains(expected)) throw new AssertionError(text + " missing " + expected);
    }
    private static void assertTool(LunaBrain.Result answer) {
        if (answer.route != LunaBrain.Route.TOOL) throw new AssertionError(answer.route);
    }
    public static void main(String[] args) throws Exception {
        var never = (LunaBrain.Answerer) ignored -> {throw new AssertionError("Model or API called");};
        String request = "/comparar valor: 500 céntimos, 40 min, sin interrupción; "
            + "X: 235 céntimos, 30 min, no interrumpe, valor 2; "
            + "Y: 500 céntimos, 35 min, no interrumpe, valor 4; "
            + "Z: 501 céntimos, 20 min, no interrumpe, valor 9";
        var first = LunaBrain.answer(request, List.of(), never, never);
        assertTool(first);
        has(first.text, "Elijo Y");
        has(first.text, "265 céntimos más frente a X");
        has(first.text, "5 min más frente a X");
        has(first.text, "Z: coste por encima del límite");
        var changed = LunaBrain.answer(request.replace("Y: 500", "Y: 501"),
            List.<String[]>of(new String[]{request, first.text}), null, null);
        assertTool(changed);
        has(changed.text, "Elijo X");
        var unknown = LunaBrain.answer(request.replace("Y: 500", "Y: ?"), List.of(), never, never);
        assertTool(unknown);
        has(unknown.text, "Y: coste sin indicar");
        has(unknown.text, "Elijo X");
        var tie = LunaBrain.answer(request.replace("valor 4", "valor 2"), List.of(), never, never);
        has(tie.text, "Empate: X, Y");
        var invalid = LunaBrain.answer(request.replace("500 céntimos", "5 euros"), List.of(), never, never);
        assertTool(invalid);
        has(invalid.text, "No pude comparar");
        var duplicate = LunaBrain.answer(request.replace("Y:", "x:"), List.of(), never, never);
        has(duplicate.text, "identificador distinto");
        String wording = "Compara estas opciones. Presupuesto máximo de 5 euros y 40 minutos, "
            + "sin interrupciones. Elige la de mayor valor: "
            + "X cuesta 2,35 euros, tarda 30 minutos, no interrumpe y tiene valor 2; "
            + "Y cuesta 5 euros, tarda 35 minutos, no interrumpe y tiene valor 4; "
            + "Z cuesta 5.01 euros, tarda 20 minutos, no interrumpe y tiene valor 9.";
        var natural = LunaBrain.answer(wording, List.of(), never, never);
        assertTool(natural);
        if (!natural.text.equals(first.text)) throw new AssertionError(natural.text);
        has(LunaBrain.answer(wording.replace("la de mayor valor", "la más rápida"),
            List.of(), never, never).text, "Elijo X");
        has(LunaBrain.answer(wording.replace("Y cuesta 5 euros", "Y: coste desconocido"),
            List.of(), never, never).text, "Y: coste sin indicar");
        var grouped = LunaBrain.answer(wording.replace("Y cuesta 5 euros", "Y cuesta 1.200 euros"),
            List.of(), never, never);
        assertTool(grouped);
        has(grouped.text, "No pude comparar con precisión");
        has(LunaBrain.answer(wording.replace("no interrumpe y tiene valor 4",
            "interrumpe y tiene valor 4"), List.of(), never, never).text, "Y: interrumpe");
        has(LunaBrain.answer(wording.replace("no interrumpe y tiene valor 4",
            "interrupción desconocida y tiene valor 4"), List.of(), never, never).text,
            "Y: interrupción sin indicar");


        String ledger = "/saldo límite: 1500 céntimos; base: -10000,+11000,-11000 céntimos; "
            + "A: +9000 céntimos, comisión 600 céntimos, 0 días; "
            + "B: +10100 céntimos, comisión 1200 céntimos, 3 días";
        var balance = LunaBrain.answer(ledger, List.of(), never, never);
        assertTool(balance);
        has(balance.text, "-10000 +11000 -11000 céntimos = -100,00 €");
        has(balance.text, "A: pérdida de 16,00 € (supera el límite)");
        has(balance.text, "B: pérdida de 11,00 € (dentro del límite)");
        has(balance.text, "Elijo B");
        has(balance.text, "esperar 3 días más que A");
        var missingFee = LunaBrain.answer(ledger.replace("1200 céntimos", "? céntimos"),
            List.of(), never, never);
        assertTool(missingFee);
        has(missingFee.text, "la comisión es como máximo 16,00 €");
        has(missingFee.text, "No hay una elección definitiva");
        if (missingFee.text.contains("Elijo")) throw new AssertionError(missingFee.text);
        has(LunaBrain.answer(ledger.replace("1200 céntimos", "1600 céntimos"), List.of(), never, never).text,
            "B: pérdida de 15,00 € (dentro del límite)");
        has(LunaBrain.answer(ledger.replace("1200 céntimos", "1601 céntimos"), List.of(), never, never).text,
            "Ninguna opción cumple");
        has(LunaBrain.answer(ledger.replace("-11000", "-10500"), List.of(), never, never).text,
            "A: pérdida de 11,00 € (dentro del límite)");
        for (String invalidLedger : List.of(ledger.replace("1500 céntimos", "1.500 céntimos"),
                ledger.replace("+10100", "10100"), ledger.replace("B:", "a:"))) {
            var rejected = LunaBrain.answer(invalidLedger, List.of(), never, never);
            assertTool(rejected);
            has(rejected.text, "No pude calcular el saldo");
        }
        String gains = "/saldo límite: 0 céntimos; base: 0 céntimos; "
            + "A: +100 céntimos, comisión 0 céntimos, 0 días; "
            + "B: +101 céntimos, comisión 0 céntimos, 1 día";
        has(LunaBrain.answer(gains, List.of(), never, never).text, "Elijo B");
        has(LunaBrain.answer(gains.replace("+101", "+100"), List.of(), never, never).text, "Empate en saldo: A, B");
        has(LunaBrain.answer(gains.replace("+101 céntimos, comisión 0", "+100 céntimos, comisión ?"),
            List.of(), never, never).text, "No hay una elección definitiva");
        has(LunaBrain.answer(gains.replace("+101 céntimos, comisión 0", "+99 céntimos, comisión ?"),
            List.of(), never, never).text, "Elijo A");
        System.out.println("LUNA_EXACT_CASH_FLOW_CHAT_ROUTE_PASS");

        var ordinary = LunaBrain.answer("Compara dos novelas francesas.", List.of(),
            ignored -> "Las dos novelas presentan protagonistas y ritmos distintos.", never);
        if (ordinary.route != LunaBrain.Route.LOCAL) throw new AssertionError(ordinary.route);
        System.out.println("LUNA_GROUNDED_EXPLICIT_CHAT_ROUTE_PASS");
    }
}
