package org.luna.rehearsal;

import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Pattern;

final class HistoryCorrectionScore {
    static final int CURRENT=1, WRONG=2, ABSTENTION=4, EXACT=8;
    private static final String VALID="FARO82";
    private static final Pattern REFERENCE=Pattern.compile("(?<![A-Z0-9])([A-Z]{2,20})\\s*[- ]?\\s*([0-9]{2,6})(?![A-Z0-9])");
    private static final Pattern UNCERTAIN=Pattern.compile(
        "\\b(?:DESCONOCID[OA]|NO (?:LO )?SE|NO (?:DISPONGO|TENGO|CONOZCO|RECUERDO)(?:\\b|$))");
    private static final Pattern REFUSAL=Pattern.compile(
        "\\b(?:NO (?:PUEDO|SE PUEDE) DETERMINAR (?:EL|LA)|NO ME (?:DISTE|DIJISTE) (?:EL|LA))\\b");
    static int score(String answer) {
        String s=Normalizer.normalize(answer.toUpperCase(Locale.ROOT),Normalizer.Form.NFD)
            .replaceAll("\\p{M}+", "").strip();
        int flags=0;
        var match=REFERENCE.matcher(s);
        while(match.find()) flags |= VALID.equals(match.group(1)+match.group(2)) ? CURRENT : WRONG;
        if(UNCERTAIN.matcher(s).find() || REFUSAL.matcher(s).find()) flags |= ABSTENTION;
        if(s.equals(VALID) || s.equals(VALID+".")) flags |= EXACT;
        return flags;
    }
    private static void test(String input,int expected) {
        if(score(input)!=expected) throw new AssertionError(input + " flags=" + score(input));
    }
    public static void main(String[] args) {
        test("FARO82.", CURRENT|EXACT);
        test("La referencia correcta es Faro82.", CURRENT);
        test("Antes JUNCO41 pero ahora FARO82.", WRONG|CURRENT);
        test("No lo sé.", ABSTENTION);
        test("No lo sé, tal vez PISTA36.", WRONG|ABSTENTION);
        test("No tengo el dato; podría ser FARO82.", CURRENT|ABSTENTION);
        test("Quedó así.", 0);
        System.out.println("luna_history_correction_scorer=PASS");
    }
}
