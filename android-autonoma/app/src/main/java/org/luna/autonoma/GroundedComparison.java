package org.luna.autonoma;

import java.math.BigDecimal;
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
    // This controlled grammar supports ASCII and the Spanish accented alphabet.
    // Unicode case folding can otherwise match a token that lower-case dispatch
    // interprets differently (e.g. "coſte" becomes MIN_TIME or "sın" permits
    // an interruption). Reject such tokens locally, never alter ordinary chat.
    private static boolean unsupportedLetters(String input) {
        return input.codePoints().anyMatch(c -> Character.isLetter(c)
            && !((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')
                || "ÁÉÍÓÚÜÑáéíóúüñ".indexOf(c) >= 0));
    }

    private static final Pattern COMMAND = Pattern.compile("(?iu)^/comparar(?:\\s|$)");
    private static final Pattern HEADER = Pattern.compile(
        "(?iu)^/comparar\\s+(valor|coste|tiempo)\\s*:\\s*([0-9]{1,9})\\s+c[eé]ntimos\\s*,\\s*"
        + "([0-9]{1,7})\\s+min\\s*,\\s*(sin interrupci[oó]n|permite interrupci[oó]n)$");
    // The option ID grammar is ASCII even when Spanish words use Unicode case folding.
    private static final Pattern LINE = Pattern.compile(
        "(?iu)^((?-iu:[A-Za-z][A-Za-z0-9_-]{0,15}))\\s*:\\s*([0-9]{1,9}|\\?)\\s+c[eé]ntimos\\s*,\\s*"
        + "([0-9]{1,7}|\\?)\\s+min\\s*,\\s*(no interrumpe|interrumpe|\\?)\\s*,\\s*valor\\s+([0-9]{1,9}|\\?)$");
    private static final String HELP =
        "No pude comparar esas opciones. Usa céntimos y minutos, con «?» si no sabes un dato. Ejemplo: "
        + "/comparar valor: 500 céntimos, 40 min, sin interrupción; "
        + "A: 235 céntimos, 30 min, no interrumpe, valor 2; B: 500 céntimos, 35 min, no interrumpe, valor 4.";


    private static final String EUROS = "([0-9]{1,7}(?:[.,][0-9]{1,2})?)\\s+euros?";
    private static final Pattern WORDING_START = Pattern.compile(
        "(?iu)^compara\\s+estas\\s+opciones[.:]\\s+presupuesto\\s+m[aá]ximo\\b");
    private static final Pattern WORDING_HEADER = Pattern.compile(
        "(?iu)^compara\\s+estas\\s+opciones[.:]\\s+presupuesto\\s+m[aá]ximo\\s+(?:de\\s+)?"
        + EUROS + "\\s+y\\s+([0-9]{1,7})\\s+minutos?,\\s*"
        + "(sin interrupciones|con interrupciones permitidas)\\.\\s*elige\\s+"
        + "(la de mayor valor|la m[aá]s barata|la m[aá]s r[aá]pida)\\s*:\\s*");
    private static final Pattern WORDING_OPTION = Pattern.compile(
        "(?iu)^((?-iu:[A-Za-z][A-Za-z0-9_-]{0,15}))\\s*:?\\s+"
        + "(?:cuesta\\s+" + EUROS + "|coste desconocido),\\s*"
        + "(?:tarda\\s+([0-9]{1,7})\\s+minutos?|duraci[oó]n desconocida),\\s*"
        + "(no interrumpe|interrumpe|interrupci[oó]n desconocida)\\s+y\\s+"
        + "(?:tiene valor\\s+([0-9]{1,9})|valor desconocido)\\.?$");
    private static final String WORDING_HELP = "No pude comparar con precisión. "
        + "Indica el presupuesto en euros, el límite en minutos, si permites interrupciones "
        + "y el objetivo. Para cada opción indica coste, minutos, si interrumpe y valor; "
        + "si falta un dato, puedes decir «coste desconocido», «duración desconocida», "
        + "«interrupción desconocida» o «valor desconocido».";

    private static Integer euroCents(String input) {
        return input == null ? null : new BigDecimal(input.replace(',', '.')).movePointRight(2).intValueExact();
    }

    /** Controlled Spanish input; never extract a partial set of facts from arbitrary prose. */
    private static String wordingRoute(String input) {
        if (!WORDING_START.matcher(input).find()) return null;
        if (input.length() > 900 || unsupportedLetters(input)) return WORDING_HELP;
        var header = WORDING_HEADER.matcher(input);
        if (!header.find()) return WORDING_HELP;
        String[] parts = input.substring(header.end()).split("\\s*;\\s*", -1);
        if (parts.length < 2 || parts.length > 5) return WORDING_HELP;
        String objective = header.group(4).toLowerCase(Locale.ROOT);
        Goal goal = objective.equals("la de mayor valor") ? Goal.MAX_VALUE
            : objective.endsWith("barata") ? Goal.MIN_COST : Goal.MIN_TIME;
        var options = new ArrayList<Option>();
        for (String part : parts) {
            var line = WORDING_OPTION.matcher(part);
            if (!line.matches()) return WORDING_HELP;
            String interrupts = line.group(4).toLowerCase(Locale.ROOT);
            options.add(new Option(line.group(1), euroCents(line.group(2)),
                line.group(3) == null ? null : Integer.valueOf(line.group(3)),
                interrupts.endsWith("desconocida") ? null : "interrumpe".equals(interrupts),
                line.group(5) == null ? null : Integer.valueOf(line.group(5))));
        }
        var limits = new Limits(euroCents(header.group(1)), Integer.parseInt(header.group(2)),
            header.group(3).toLowerCase(Locale.ROOT).startsWith("sin"), goal);
        return decideAndDescribe(options, limits);
    }

    /** Null leaves ordinary chat unchanged; a malformed explicit command stays local. */
    static String route(String input) {
        if (input == null) return null;
        input = input.strip();
        String cashFlow = CashFlow.route(input);
        if (cashFlow != null) return cashFlow;
        if (!COMMAND.matcher(input).find()) return wordingRoute(input);
        if (input.length() > 900 || unsupportedLetters(input)) return HELP;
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
        return decideAndDescribe(options, limits);
    }

    private static String decideAndDescribe(List<Option> options, Limits limits) {
        try {
            return describe(compare(options, limits), options, limits.goal());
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

    /**
     * Explicit hypothetical cash flows in exact EUR cents, never extracted from
     * unrelated chat. A missing fee is not zero; zero is only its upper-net bound.
     */
    private static final class CashFlow {
        private static final Pattern COMMAND = Pattern.compile("(?iu)^/saldo(?:\\s|$)");
        private static final Pattern HEADER = Pattern.compile(
            "(?iu)^/saldo\\s+l[ií]mite\\s*:\\s*([0-9]{1,9})\\s+c[eé]ntimos$");
        private static final String FLOW = "[+-][0-9]{1,9}(?:\\s*,\\s*[+-][0-9]{1,9}){0,7}";
        private static final Pattern BASE = Pattern.compile(
            "(?iu)^base\\s*:\\s*(" + FLOW + "|0)\\s+c[eé]ntimos$");
        private static final Pattern OPTION = Pattern.compile(
            "(?iu)^((?-iu:[A-Za-z][A-Za-z0-9_-]{0,15}))\\s*:\\s*(" + FLOW + "|0)\\s+c[eé]ntimos\\s*,\\s*"
            + "comisi[oó]n\\s+([0-9]{1,9}|\\?)\\s+c[eé]ntimos\\s*,\\s*([0-9]{1,5})\\s+d[ií]as?$");
        private static final String HELP = "No pude calcular el saldo. Escribe importes en céntimos "
            + "con + para cobros y - para pagos. Usa «?» para una comisión desconocida. Ejemplo: "
            + "/saldo límite: 1500 céntimos; base: -10000,+11000,-11000 céntimos; "
            + "A: +9000 céntimos, comisión 600 céntimos, 0 días; "
            + "B: +10100 céntimos, comisión ? céntimos, 3 días.";

        private record Choice(String name, long movement, Long fee, int days) {}
        private record Total(Choice choice, long beforeFee, Long net) {}

        private CashFlow() {}

        private static long sum(String expression) {
            long sum = 0;
            for (String part : expression.split("\\s*,\\s*")) sum += Long.parseLong(part);
            return sum;
        }

        static String route(String input) {
            if (!COMMAND.matcher(input).find()) return null;
            if (input.length() > 900 || unsupportedLetters(input)) return HELP;
            String[] parts = input.split("\\s*;\\s*", -1);
            if (parts.length < 4 || parts.length > 7) return HELP;
            var header = HEADER.matcher(parts[0]);
            var baseline = BASE.matcher(parts[1]);
            if (!header.matches() || !baseline.matches()) return HELP;
            long maxLoss = Long.parseLong(header.group(1));
            String expression = baseline.group(1).replaceAll("\\s*,\\s*", " ");
            long base = sum(baseline.group(1));
            var choices = new ArrayList<Choice>();
            var names = new HashSet<String>();
            for (int i = 2; i < parts.length; i++) {
                var line = OPTION.matcher(parts[i]);
                if (!line.matches()) return HELP;
                String name = line.group(1);
                if (!names.add(name.toUpperCase(Locale.ROOT))) return HELP;
                choices.add(new Choice(name, sum(line.group(2)), "?".equals(line.group(3))
                    ? null : Long.valueOf(line.group(3)), Integer.parseInt(line.group(4))));
            }
            return describe(base, expression, maxLoss, choices);
        }

        private static String euros(long cents) {
            long absolute = Math.abs(cents);
            return (cents < 0 ? "-" : "") + absolute / 100 + ","
                + (absolute % 100 < 10 ? "0" : "") + absolute % 100 + " €";
        }

        private static String days(int n) { return n + (n == 1 ? " día" : " días"); }

        private static String describe(long base, String expression, long maxLoss, List<Choice> choices) {
            var out = new StringBuilder("Movimientos comunes: ").append(expression)
                .append(" céntimos = ").append(euros(base))
                .append(". Límite de pérdida: ").append(euros(maxLoss)).append(".");
            var rows = new ArrayList<Total>();
            var winners = new ArrayList<Total>();
            Long best = null;
            for (Choice choice : choices) {
                long gross = base + choice.movement();
                Long net = choice.fee() == null ? null : gross - choice.fee();
                var row = new Total(choice, gross, net);
                rows.add(row);
                out.append("\n").append(choice.name()).append(": ");
                if (net == null) {
                    if (gross < -maxLoss) out.append("supera el límite incluso sin comisión");
                    else out.append("cumple solo si la comisión es como máximo ")
                        .append(euros(gross + maxLoss));
                } else {
                    if (net < 0) out.append("pérdida de ").append(euros(-net));
                    else if (net > 0) out.append("ganancia de ").append(euros(net));
                    else out.append("saldo de ").append(euros(0));
                    out.append(net >= -maxLoss ? " (dentro del límite)" : " (supera el límite)");
                    if (net >= -maxLoss) {
                        if (best == null || net > best) {
                            best = net;
                            winners.clear();
                        }
                        if (net.equals(best)) winners.add(row);
                    }
                }
                out.append(". Flujo de la opción: ").append(euros(choice.movement()));
                if (choice.fee() != null) out.append("; comisión: ").append(euros(choice.fee()));
                out.append(". Plazo: ").append(days(choice.days())).append(".");
            }
            for (Total row : rows) {
                if (row.net() == null && row.beforeFee() >= -maxLoss
                        && (best == null || row.beforeFee() >= best)) {
                    return out.append("\nNo hay una elección definitiva: falta confirmar la comisión de ")
                        .append(row.choice().name()).append(".").toString();
                }
            }
            if (winners.isEmpty()) return out.append("\nNinguna opción cumple el límite.").toString();
            if (winners.size() > 1) {
                var tied = new ArrayList<String>();
                for (Total row : winners) tied.add(row.choice().name());
                tied.sort(String::compareTo);
                return out.append("\nEmpate en saldo: ").append(String.join(", ", tied)).append(".").toString();
            }
            Choice winner = winners.get(0).choice();
            out.append("\nElijo ").append(winner.name()).append(": es el mejor saldo dentro del límite.");
            for (Choice other : choices) {
                if (winner.days() > other.days()) out.append(" Requiere esperar ")
                    .append(days(winner.days() - other.days())).append(" más que ")
                    .append(other.name()).append(".");
            }
            return out.toString();
        }
    }
}
