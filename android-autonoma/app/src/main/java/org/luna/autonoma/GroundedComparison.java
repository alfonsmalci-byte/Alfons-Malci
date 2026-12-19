package org.luna.autonoma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Locale;
import java.util.regex.Pattern;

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
    private static final Pattern COMMAND = Pattern.compile("(?iu)^/comparar(?:\\s|$)");
    private static final Pattern HEADER = Pattern.compile(
        "(?iu)^/comparar\\s+(valor|coste|tiempo)\\s*:\\s*([0-9]{1,9})\\s+c[eé]ntimos\\s*,\\s*"
        + "([0-9]{1,7})\\s+min\\s*,\\s*(sin interrupci[oó]n|permite interrupci[oó]n)$");
    private static final Pattern LINE = Pattern.compile(
        "(?iu)^([a-z][a-z0-9_-]{0,15})\\s*:\\s*([0-9]{1,9}|\\?)\\s+c[eé]ntimos\\s*,\\s*"
        + "([0-9]{1,7}|\\?)\\s+min\\s*,\\s*(no interrumpe|interrumpe|\\?)\\s*,\\s*valor\\s+([0-9]{1,9}|\\?)$");
    private static final String HELP =
        "No pude comparar esas opciones. Usa céntimos y minutos, con «?» si no sabes un dato. Ejemplo: "
        + "/comparar valor: 500 céntimos, 40 min, sin interrupción; "
        + "A: 235 céntimos, 30 min, no interrumpe, valor 2; B: 500 céntimos, 35 min, no interrumpe, valor 4.";

    /** Null leaves ordinary chat unchanged; a malformed explicit command stays local. */
    static String route(String input) {
        if (input == null || !COMMAND.matcher(input.stripLeading()).find()) return null;
        if (input.length() > 900) return HELP;
        String[] parts = input.strip().split("\\s*;\\s*", -1);
        if (parts.length < 3 || parts.length > 6) return HELP;
        var header = HEADER.matcher(parts[0]);
        if (!header.matches()) return HELP;
        Goal goal = switch (header.group(1).toLowerCase(Locale.ROOT)) {
            case "valor" -> Goal.MAX_VALUE;
            case "coste" -> Goal.MIN_COST;
            default -> Goal.MIN_TIME;
        };
        var options = new ArrayList<Option>();
        for (int i = 1; i < parts.length; i++) {
            var line = LINE.matcher(parts[i]);
            if (!line.matches()) return HELP;
            String interrupts = line.group(4).toLowerCase(Locale.ROOT);
            options.add(new Option(line.group(1), integerOrUnknown(line.group(2)),
                integerOrUnknown(line.group(3)),
                "?".equals(interrupts) ? null : "interrumpe".equals(interrupts),
                integerOrUnknown(line.group(5))));
        }
        var limits = new Limits(Integer.parseInt(header.group(2)), Integer.parseInt(header.group(3)),
            header.group(4).toLowerCase(Locale.ROOT).startsWith("sin"), goal);
        try {
            return describe(compare(options, limits), options, goal);
        } catch (IllegalArgumentException duplicate) {
            return "Cada opción necesita un identificador distinto. No hice una elección.";
        }
    }

    private static Integer integerOrUnknown(String value) {
        return "?".equals(value) ? null : Integer.valueOf(value);
    }

    private static String describe(Result result, List<Option> options, Goal goal) {
        var out = new StringBuilder();
        if (result.best().isEmpty()) out.append("Ninguna opción cumple los límites con los datos disponibles.");
        else if (result.best().size() > 1)
            out.append("Empate: ").append(String.join(", ", result.best()))
               .append(". Los datos no justifican elegir una sola opción.");
        else {
            String name = result.best().get(0);
            Option best = options.stream().filter(o -> o.name().equals(name)).findFirst().orElseThrow();
            out.append("Elijo ").append(name).append(": cumple los límites y tiene ")
               .append(switch (goal) {
                   case MAX_VALUE -> "el mayor valor indicado (" + best.value() + ")";
                   case MIN_COST -> "el menor coste";
                   case MIN_TIME -> "el menor tiempo";
               })
               .append(". Consecuencia: cuesta ").append(best.cents())
               .append(" céntimos y requiere ").append(best.minutes()).append(" min");
            if (!result.tradeoffs().isEmpty()) {
                var differences = new ArrayList<String>();
                for (Tradeoff tradeoff : result.tradeoffs()) {
                    String difference = switch (tradeoff.field()) {
                        case COST -> tradeoff.additionalUnits() + " céntimos más";
                        case TIME -> tradeoff.additionalUnits() + " min más";
                        case VALUE -> tradeoff.additionalUnits() + " puntos de valor menos";
                        case INTERRUPTION -> throw new IllegalStateException("Unexpected comparison field");
                    };
                    differences.add(difference + " frente a " + tradeoff.option());
                }
                out.append(" (").append(String.join("; ", differences)).append(")");
            }
            out.append(".");
        }
        for (Exclusion exclusion : result.excluded()) {
            var reasons = new ArrayList<String>();
            for (Block block : exclusion.blocks()) {
                String field = switch (block.field()) {
                    case COST -> "coste";
                    case TIME -> "tiempo";
                    case VALUE -> "valor";
                    case INTERRUPTION -> "interrupción";
                };
                reasons.add(switch (block.reason()) {
                    case MISSING -> field + " sin indicar";
                    case OVER_LIMIT -> field + " por encima del límite";
                    case DISALLOWED -> "interrumpe";
                });
            }
            out.append("\n").append(exclusion.option()).append(": ")
               .append(String.join(", ", reasons)).append(".");
        }
        return out.toString();
    }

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
