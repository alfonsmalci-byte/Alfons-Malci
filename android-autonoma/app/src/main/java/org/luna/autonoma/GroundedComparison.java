package org.luna.autonoma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;

/**
 * Compares facts actually supplied to the tool. Missing information is not a
 * favorable assumption, and an objective tie is not broken by input order.
 */
final class GroundedComparison {
    enum Goal { MAX_VALUE, MIN_COST, MIN_TIME }
    enum Field { COST, TIME, INTERRUPTION, VALUE }
    enum Issue { MISSING, OVER_LIMIT, DISALLOWED }
    record Option(String name, Integer cents, Integer minutes, Boolean interrupts, Integer value) {
        Option {
            if (name == null || !name.matches("[A-Za-z][A-Za-z0-9_-]{0,15}"))
                throw new IllegalArgumentException("Invalid option identifier");
            if (negative(cents) || negative(minutes) || negative(value))
                throw new IllegalArgumentException("Negative fact");
        }
    }

    record Limits(int cents, int minutes, boolean requireUninterrupted, Goal goal) {
        Limits {
            if (cents < 0 || minutes < 0) throw new IllegalArgumentException("Negative limit");
            Objects.requireNonNull(goal);
        }
    }

    record Block(Field field, Issue reason) {}
    record Exclusion(String option, List<Block> blocks) {}
    record Tradeoff(String option, Field field, int additionalUnits) {}
    record Result(List<String> best, List<Exclusion> excluded, List<Tradeoff> tradeoffs) {}

    private GroundedComparison() {}
    private static boolean negative(Integer value) { return value != null && value < 0; }

    static Result compare(List<Option> options, Limits limits) {
        Objects.requireNonNull(options);
        Objects.requireNonNull(limits);
        if (options.size() < 2 || options.size() > 5)
            throw new IllegalArgumentException("Require two to five options");
        var identifiers = new HashSet<String>();
        var eligible = new ArrayList<Option>();
        var excluded = new ArrayList<Exclusion>();
        for (Option o : options) {
            Objects.requireNonNull(o);
            if (!identifiers.add(o.name().toUpperCase(java.util.Locale.ROOT)))
                throw new IllegalArgumentException("Duplicate alternative");
            var blocks = new ArrayList<Block>();
            compareLimit(blocks, Field.COST, o.cents(), limits.cents());
            compareLimit(blocks, Field.TIME, o.minutes(), limits.minutes());
            if (limits.requireUninterrupted()) {
                if (o.interrupts() == null) blocks.add(new Block(Field.INTERRUPTION, Issue.MISSING));
                else if (o.interrupts()) blocks.add(new Block(Field.INTERRUPTION, Issue.DISALLOWED));
            }
            if (limits.goal() == Goal.MAX_VALUE && o.value() == null)
                blocks.add(new Block(Field.VALUE, Issue.MISSING));
            if (blocks.isEmpty()) eligible.add(o);
            else excluded.add(new Exclusion(o.name(), List.copyOf(blocks)));
        }
        var best = new ArrayList<Option>();
        for (Option option : eligible) {
            if (best.isEmpty()) best.add(option);
            else {
                int order = compareGoal(option, best.get(0), limits.goal());
                if (order < 0) best.clear();
                if (order <= 0) best.add(option);
            }
        }
        var tradeoffs = new ArrayList<Tradeoff>();
        if (best.size() == 1) {
            Option pick = best.get(0);
            for (Option alt : eligible) {
                if (alt == pick) continue;
                if (pick.cents() > alt.cents())
                    tradeoffs.add(new Tradeoff(alt.name(), Field.COST, pick.cents() - alt.cents()));
                if (pick.minutes() > alt.minutes())
                    tradeoffs.add(new Tradeoff(alt.name(), Field.TIME, pick.minutes() - alt.minutes()));
                if (pick.value() != null && alt.value() != null && pick.value() < alt.value())
                    tradeoffs.add(new Tradeoff(alt.name(), Field.VALUE, alt.value() - pick.value()));
            }
        }
        var bestNames = new ArrayList<String>();
        for (Option option : best) bestNames.add(option.name());
        return new Result(List.copyOf(bestNames), List.copyOf(excluded), List.copyOf(tradeoffs));
    }

    private static void compareLimit(List<Block> out, Field field, Integer fact, int limit) {
        if (fact == null) out.add(new Block(field, Issue.MISSING));
        else if (fact > limit) out.add(new Block(field, Issue.OVER_LIMIT));
    }

    /** Negative means a strictly better candidate for the chosen objective. */
    private static int compareGoal(Option a, Option b, Goal goal) {
        return switch (goal) {
            case MAX_VALUE -> Integer.compare(b.value(), a.value());
            case MIN_COST -> Integer.compare(a.cents(), b.cents());
            case MIN_TIME -> Integer.compare(a.minutes(), b.minutes());
        };
    }
}
