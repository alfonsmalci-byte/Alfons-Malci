package org.luna.autonoma;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.text.Normalizer;
import java.time.Clock;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

final class LocalTools {
    private static final Locale SPANISH = new Locale("es", "ES");
    private static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern(
            "EEEE d 'de' MMMM 'de' uuuu", SPANISH);
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm", SPANISH);
    private static final MathContext MATH = new MathContext(24, RoundingMode.HALF_EVEN);
    private static final BigDecimal MAX_MAGNITUDE = new BigDecimal("1e24");

    private static final String NUMERIC_ONLY =
        "(\\s*[,;]?\\s*(?:y\\s+)?responde\\s+solo\\s+con\\s+el\\s+n[úu]mero)?";
    private static final Pattern CALCULATE = Pattern.compile(
        "(?iu)^\\s*calcula\\s+([0-9+×÷−*/(),.\\- \\t]{1,96}?)"+NUMERIC_ONLY+"\\s*[?!.]?\\s*$");
    private static final Pattern DOUBLE = Pattern.compile(
        "(?iu)^\\s*(?:ahora\\s+)?duplica\\s+(?:ese|el)\\s+resultado"+NUMERIC_ONLY+"\\s*[?!.]?\\s*$");
    private static final Pattern ARITHMETIC_SIGN = Pattern.compile("[+×÷−*/\\-]");
    private static final Pattern NUMBER = Pattern.compile("-?[0-9]{1,25}(?:,[0-9]{1,24})?");

    private LocalTools() {}

    static String routeWithHistory(String input,List<String[]> recent) {
        String direct=route(input);
        if(direct!=null||input==null||input.length()>160)return direct;
        var follow=DOUBLE.matcher(input);
        if(!follow.matches())return null;
        // Treat the stored reply as corroboration, not as the source for an exact calculation.
        if(recent==null||recent.isEmpty())return "No encuentro un cálculo anterior que pueda comprobar.";
        String[] last=recent.get(recent.size()-1);
        String previous=last!=null&&last.length==2?route(last[0]):null;
        if(previous==null||!previous.equals(last[1]))
            return "No encuentro un cálculo anterior que pueda comprobar.";
        String value=previous.startsWith("= ")?previous.substring(2):previous;
        if(!NUMBER.matcher(value).matches())return "No encuentro un cálculo anterior que pueda comprobar.";
        try {
            BigDecimal doubled=bound(new BigDecimal(value.replace(',','.')).multiply(BigDecimal.valueOf(2),MATH));
            return pretty(doubled,follow.group(1)!=null);
        } catch(ArithmeticException ex) {
            return "No se puede calcular: resultado fuera del límite.";
        }
    }

    private static String pretty(BigDecimal value,boolean numericOnly) {
        return (numericOnly?"":"= ")+value.stripTrailingZeros().toPlainString().replace('.',',');
    }

    static String summary() {
        return "Locales, sin Internet: fecha y hora del móvil y cálculo básico. "
                + "Prueba «¿Qué día es hoy?», «¿Qué hora es?» o «/calcular (3+5)*2».";
    }

    static String route(String input) { return route(input, Clock.systemDefaultZone()); }

    static String route(String input, Clock clock) {
        if (input == null || input.length() > 160) return null;
        String raw = input.trim();
        String normalized = Normalizer.normalize(raw.toLowerCase(Locale.ROOT), Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "").replaceAll("^[¿¡]+|[?!.]+$", "")
                .trim().replaceAll("\\s+", " ");
        switch (normalized) {
            case "/fecha":
            case "que dia es hoy":
            case "cual es la fecha de hoy":
            case "que fecha es hoy":
            case "me puedes decir que dia es hoy":
            case "dime la fecha de hoy":
                return "Hoy es " + ZonedDateTime.now(clock).format(DATE) + ".";
            case "/hora":
            case "que hora es":
            case "dime la hora":
            case "que hora es ahora":
            case "me puedes decir que hora es":
                return "Son las " + ZonedDateTime.now(clock).format(TIME) + " (hora del móvil).";
            default:
                break;
        }

        String lower = raw.toLowerCase(Locale.ROOT);
        if (lower.equals("/calcular")) return "Escribe, por ejemplo, /calcular (3+5)*2.";
        boolean numericOnly=false;
        String expression;
        if(lower.startsWith("/calcular ")) {
            expression=raw.substring("/calcular ".length()).trim();
        } else {
            var match=CALCULATE.matcher(raw);
            if(!match.matches()||!ARITHMETIC_SIGN.matcher(match.group(1)).find())return null;
            expression=match.group(1).trim();
            numericOnly=match.group(2)!=null;
        }
        expression=expression.replace('×', '*').replace('÷', '/').replace('−', '-');
        if (expression.isEmpty() || expression.length() > 96) {
            return "El cálculo admite hasta 96 caracteres.";
        }
        try {
            Parser parser = new Parser(expression);
            BigDecimal result = parser.expression(0);
            parser.space();
            if (parser.pos != expression.length()) throw new IllegalArgumentException();
            return pretty(result,numericOnly);
        } catch (ArithmeticException exception) {
            return "No se puede calcular: división por cero o resultado fuera del límite.";
        } catch (IllegalArgumentException exception) {
            return "Usa números, paréntesis y los signos +, −, × y ÷, por ejemplo /calcular (3+5)*2.";
        }
    }

    private static final class Parser {
        final String text;
        int pos;
        Parser(String text) { this.text = text; }

        void space() {
            while (pos < text.length() && (text.charAt(pos) == ' ' || text.charAt(pos) == '\t')) pos++;
        }

        boolean take(char c) {
            space();
            if (pos == text.length() || text.charAt(pos) != c) return false;
            pos++;
            return true;
        }

        BigDecimal expression(int depth) {
            BigDecimal v = product(depth);
            for (;;) {
                if (take('+')) v = bound(v.add(product(depth), MATH));
                else if (take('-')) v = bound(v.subtract(product(depth), MATH));
                else return v;
            }
        }

        BigDecimal product(int depth) {
            BigDecimal v = atom(depth);
            for (;;) {
                if (take('*')) v = bound(v.multiply(atom(depth), MATH));
                else if (take('/')) v = bound(v.divide(atom(depth), MATH));
                else return v;
            }
        }

        BigDecimal atom(int depth) {
            if (depth > 12) throw new IllegalArgumentException();
            if (take('+')) return atom(depth + 1);
            if (take('-')) return atom(depth + 1).negate();
            if (take('(')) {
                BigDecimal value = expression(depth + 1);
                if (!take(')')) throw new IllegalArgumentException();
                return value;
            }
            space();
            int begin = pos;
            int digits = 0;
            while (digit()) { pos++; digits++; }
            if (pos < text.length() && (text.charAt(pos) == '.' || text.charAt(pos) == ',')) {
                pos++;
                while (digit()) { pos++; digits++; }
            }
            if (digits == 0 || digits > 18) throw new IllegalArgumentException();
            return new BigDecimal(text.substring(begin, pos).replace(',', '.'));
        }

        boolean digit() {
            return pos < text.length() && text.charAt(pos) >= '0' && text.charAt(pos) <= '9';
        }
    }

    private static BigDecimal bound(BigDecimal result) {
        if (result.abs().compareTo(MAX_MAGNITUDE) > 0) throw new ArithmeticException();
        // Keep extremely small formatted values short even after chained division.
        if (result.scale() > 24) result = result.setScale(24, RoundingMode.HALF_EVEN);
        return result;
    }
}
