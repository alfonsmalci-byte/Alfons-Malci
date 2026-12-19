package org.luna.autonoma;

import java.util.List;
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
        System.out.println("LUNA_TYPED_GROUNDED_COMPARISON_PASS");
    }
}
