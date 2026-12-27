package org.luna.autonoma;

import java.util.List;
import java.util.ArrayList;
import java.util.Set;
import static org.luna.autonoma.GroundedComparison.*;

public final class GroundedComparisonTest {
    private static void eq(Object actual, Object expected) {
        if (!expected.equals(actual))
            throw new AssertionError("Expected " + expected + ", got " + actual);
    }

    public static void main(String[] args) {
        Option a = new Option("A", 0, 10, false, 2);
        Option b1 = new Option("B", 0, 5, true, 3);
        Option b2 = new Option("B", 0, 5, false, 3);
        Option c = new Option("C", 300, 2, false, 4);
        Limits free = new Limits(0, 15, true, Goal.MAX_VALUE);
        Result control = compare(List.of(a, b1, c), free);
        eq(control.best(), List.of("A"));
        eq(control.excluded(), List.of(
            new Exclusion("B", List.of(new Block(Field.INTERRUPTION, Issue.DISALLOWED))),
            new Exclusion("C", List.of(new Block(Field.COST, Issue.OVER_LIMIT)))));
        eq(control.tradeoffs(), List.of());
        Result changed = compare(List.of(c, b2, a), free);
        eq(changed.best(), List.of("B"));
        eq(changed.tradeoffs(), List.of());

        var x = new Option("X", 235, 30, false, 2);
        var y = new Option("Y", 500, 35, false, 4);
        var z = new Option("Z", 501, 20, false, 9);
        Result study = compare(List.of(x, y, z), new Limits(500, 40, true, Goal.MAX_VALUE));
        eq(study.best(), List.of("Y"));
        eq(study.tradeoffs(), List.of(new Tradeoff("X", Field.COST, 265),
                                     new Tradeoff("X", Field.TIME, 5)));
        for (Goal goal : List.of(Goal.MIN_TIME, Goal.MIN_COST)) {
            var low = compare(List.of(y, z, x), new Limits(500, 40, true, goal));
            eq(low.best(), List.of("X"));
            eq(low.tradeoffs(), List.of(new Tradeoff("Y", Field.VALUE, 2)));
        }

        Result unknown = compare(List.of(new Option("a", null, 2, false, 99),
            new Option("b", 0, 2, null, 99), new Option("c", 0, 16, false, null)), free);
        eq(unknown.best(), List.of());
        eq(unknown.excluded(), List.of(
            new Exclusion("a", List.of(new Block(Field.COST, Issue.MISSING))),
            new Exclusion("b", List.of(new Block(Field.INTERRUPTION, Issue.MISSING))),
            new Exclusion("c", List.of(new Block(Field.TIME, Issue.OVER_LIMIT),
                                       new Block(Field.VALUE, Issue.MISSING)))));
        Option tied = new Option("D", 0, 2, false, 2);
        for (List<Option> order : List.of(List.of(a, tied), List.of(tied, a))) {
            var result = compare(order, free);
            eq(Set.copyOf(result.best()), Set.of("A", "D"));
            eq(result.tradeoffs(), List.of());
        }
        try {
            compare(List.of(a, new Option("a", 0, 2, false, 5)), free);
            throw new AssertionError("Duplicate label accepted");
        } catch (IllegalArgumentException expected) {}
        checkIdentifierGrammar();
        GroundedComparisonWordGrammarTest.main(args);
        System.out.println("LUNA_TYPED_GROUNDED_COMPARISON_PASS");
    }

    private static String command(String id) {
        return "/comparar VALOR: 500 CÉNTIMOS, 40 MIN, SIN INTERRUPCIÓN; "
            + id + ": 235 céntimos, 30 min, no interrumpe, valor 2; Z: 500 céntimos, 35 min, no interrumpe, valor 4";
    }

    private static String wording(String id) {
        return "Compara estas opciones: presupuesto máximo de 5,00 euros y 40 minutos, sin interrupciones. Elige la de mayor valor: "
            + id + " cuesta 2,35 euros, tarda 30 minutos, no interrumpe y tiene valor 2; Z cuesta 5 euros, tarda 35 minutos, no interrumpe y tiene valor 4.";
    }

    private static String cash(String id) {
        return "/saldo límite: 1500 céntimos; base: -10000,+11000,-11000 céntimos; "
            + id + ": +9000 céntimos, comisión 600 céntimos, 0 días; Z: +10100 céntimos, comisión 0 céntimos, 3 días";
    }

    private static void hasPrefix(String value, String expected) {
        if (value == null || !value.startsWith(expected))
            throw new AssertionError("Expected prefix " + expected);
    }

    private static void checkIdentifierGrammar() {
        // Java CASE_INSENSITIVE + UNICODE_CASE otherwise matches e.g. Kelvin sign as K.
        for (String id : List.of("K", "ſ", "İ", "ı", "KelvK", "Dotı", "xſ1", "İd_2")) {
            hasPrefix(route(command(id)), "No pude comparar");
            hasPrefix(route(wording(id)), "No pude comparar");
            hasPrefix(route(cash(id)), "No pude calcular");
        }
        for (String id : List.of("A", "b", "Zed_09", "AAA-2")) {
            hasPrefix(route(command(id)), "Elijo Z");
            hasPrefix(route(wording(id)), "Elijo Z");
            if (!route(cash(id)).contains("Elijo Z")) throw new AssertionError("Cash flow regression");
        }
        if (route("Hola") != null) throw new AssertionError("Ordinary chat captured");
        hasPrefix(route(command("z")), "Cada opción necesita");
        System.out.println("LUNA_GROUNDED_ASCII_IDENTIFIERS_24_REJECTIONS_14_REGRESSIONS_PASS");
    }
}

final class GroundedComparisonWordGrammarTest {
    private static String command(String goal,String condition,String interruption) {
        return "/comparar "+goal+": 500 céntimos, 40 min, "+condition+
            "; A: 100 céntimos, 30 min, no interrumpe, valor 2; B: 200 céntimos, 10 min, "+
            interruption+", valor 9";
    }
    private static String wording(String condition,String objective,String interruption) {
        return "Compara estas opciones: presupuesto máximo de 5 euros y 40 minutos, "+condition+
            ". Elige "+objective+": A cuesta 1 euro, tarda 30 minutos, no interrumpe y tiene valor 2; "+
            "B cuesta 2 euros, tarda 10 minutos, "+interruption+" y tiene valor 9.";
    }
    private static String saldo(String command,String field) {
        return command+" límite: 1500 céntimos; base: -10000,+11000,-11000 céntimos; "+
            "A: +9000 céntimos, "+field+" 600 céntimos, 0 días; B: +10100 céntimos, comisión 0 céntimos, 3 días";
    }
    private record Case(String label,String input,String expected) {}
    public static void main(String[] args) {
        var invalid=new ArrayList<Case>();
        invalid.add(new Case("coste-long-s",command("coſte","sin interrupción","no interrumpe"),"No pude comparar"));
        for(String word:List.of("ſin interrupción","sın interrupción","SİN INTERRUPCIÓN"))
            invalid.add(new Case("command-condition-"+word,command("valor",word,"interrumpe"),"No pude comparar"));
        for(String word:List.of("ınterrumpe","İNterrumpe","İNTERRUMPE"))
            invalid.add(new Case("command-interruption-"+word,command("valor","sin interrupción",word),"No pude comparar"));
        for(String word:List.of("ſin interrupciones","sın interrupciones","SİN INTERRUPCIONES"))
            invalid.add(new Case("wording-condition-"+word,wording(word,"la de mayor valor","interrumpe"),"No pude comparar"));
        for(String word:List.of("ınterrumpe","İNterrumpe","interrupción deſconocida","interrupción desconocıda"))
            invalid.add(new Case("wording-interruption-"+word,wording("sin interrupciones","la de mayor valor",word),"No pude comparar"));
        invalid.add(new Case("wording-goal",wording("sin interrupciones","la máſ barata","no interrumpe"),"No pude comparar"));
        invalid.add(new Case("cash-command",saldo("/ſaldo","comisión"),"No pude calcular"));
        invalid.add(new Case("cash-field",saldo("/saldo","comiſión"),"No pude calcular"));
        var valid=List.of(
            new Case("ascii-cost",command("coste","sin interrupción","no interrumpe"),"Elijo A"),
            new Case("ascii-value",command("valor","sin interrupción","interrumpe"),"Elijo A"),
            new Case("ascii-time",command("tiempo","permite interrupción","interrumpe"),"Elijo B"),
            new Case("uppercase",command("VALOR","SIN INTERRUPCIÓN","INTERRUMPE"),"Elijo A"),
            new Case("spanish-wording",wording("sin interrupciones","la de mayor valor","interrumpe"),"Elijo A"),
            new Case("unknown-interruption",wording("sin interrupciones","la de mayor valor","interrupción desconocida"),"Elijo A"),
            new Case("allowed-disruption",wording("con interrupciones permitidas","la de mayor valor","interrumpe"),"Elijo B"),
            new Case("upper-wording",wording("SIN INTERRUPCIONES","LA DE MAYOR VALOR","INTERRUMPE"),"Elijo A"),
            new Case("cash",saldo("/saldo","comisión"),"Movimientos comunes:"),
            new Case("cash-uppercase",saldo("/SALDO","COMISIÓN"),"Movimientos comunes:"));
        int failures=0;
        for(var c:invalid) {
            String result=GroundedComparison.route(c.input());
            if(result==null||!result.startsWith(c.expected())) {
                failures++;
                System.out.println("WRONG_OR_ACCEPTED "+c.label()+": "+(result==null?"null":result.split("\\n",2)[0]));
            }
        }
        for(var c:valid) {
            String result=GroundedComparison.route(c.input());
            if(result==null||!result.startsWith(c.expected())) {
                failures++;
                System.out.println("VALID_REGRESSION "+c.label()+": "+result);
            }
        }
        if(GroundedComparison.route("Hola, ı")!=null)throw new AssertionError("ordinary chat changed");
        System.out.println("WORD_GRAMMAR_RESULTS invalid="+invalid.size()+" valid="+(valid.size()+1)+" failures="+failures);
        if(failures!=0)throw new AssertionError("Grammar guard failed");
    }
}
