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
    private static final Pattern INLINE_CALCULATION = Pattern.compile(
        "(?iu)^\\s*¿?\\s*(cu[aá]nto\\s+(?:es|da)\\s+)?([0-9+×÷−*/(),.\\- \\t]{1,96}?)"
        +NUMERIC_ONLY+"\\s*[?!.]?\\s*$");
    // Colloquial Spanish requests still need a clearly written binary operation.
    // Do not extract numbers freely from prose, references, dates, times or quoted text.
    private static final Pattern COLLOQUIAL_CALCULATION = Pattern.compile(
        "(?iu)^\\h*¿?\\h*(?:(?:me\\h+puedes\\h+decir|puedes\\h+decirme|dime)\\h+)?"
        + "(?:(?:cu[aá]nto|cu[aá]ndo|qu[aá]n[dt]o)\\h+(?:hace|hase)"
        + "|cu[aá]nto\\h+(?:es|da))(?:\\h*:\\h*|\\h+)"
        + "([0-9+×÷−*/(),.\\- \\t]{1,96}?)"+NUMERIC_ONLY+"\\h*[?!.]?\\h*$");
    private static final Pattern COLLOQUIAL_BINARY =
        Pattern.compile("[0-9)](?:\\h*[+×÷*]\\h*|\\h+[-−/]\\h+)[-+−(0-9]");
    private static final Pattern UNAMBIGUOUS_BINARY = Pattern.compile("[0-9)]\\s*[×÷]\\s*[-−(0-9]");
    private static final Pattern SIMPLE_ROOT = Pattern.compile(
        "(?iu)^\\s*¿?\\s*(?:/calcular\\s+|calcula\\s+|cu[aá]nto\\s+es\\s+|cu[aá]l\\s+es\\s+la\\s+)?"
        + "(?:√\\s*|(?:la\\s+)?ra[ií]z\\s+cuadrada\\s+de\\s+)"
        + "([-−]?[0-9]{1,12}(?:[.,][0-9]{1,9})?)\\s*[?!.]?\\s*$");
    private static final Pattern DOUBLE = Pattern.compile(
        "(?iu)^\\s*(?:ahora\\s+)?duplica\\s+(?:ese|el)\\s+resultado"+NUMERIC_ONLY+"\\s*[?!.]?\\s*$");
    private static final Pattern ARITHMETIC_SIGN = Pattern.compile("[+×÷−*/\\-]");
    private static final Pattern NUMBER = Pattern.compile("-?[0-9]{1,25}(?:,[0-9]{1,24})?");


    private static final String METERS = "([0-9]{1,6}(?:[.,][0-9]{1,4})?) *m\\b";
    private static final String AREA_QUERY_TEXT =
        "cu[aá]l es (?:(?:la|el) )?(?:superficie|[aá]rea) total de las paredes";
    private static final Pattern WALL_AREA = Pattern.compile(
        "(?iu)^\\s*¿?"+AREA_QUERY_TEXT+"\\s*[?!.]?(\\s+responde solo con el resultado en m(?:²|2)[.!]?)?\\s*$");
    private static final Pattern WALL_DIMENSIONS = Pattern.compile(
        "(?iu)^\\s*(?:hay tres paredes de|son) "+METERS+", *"+METERS+" +y +"+METERS
        +" +de ancho,? +con +"+METERS+" +de altura\\.?\\s*(?:no incluyas el techo\\.?)?\\s*$");


    private static final String LENGTH_VALUE = "([0-9]{1,6}(?:[.,][0-9]{1,4})?)";
    private static final Pattern WALL_CALLBACK = Pattern.compile(
        "(?iu)^\\s*¿?cu[aá]ntos metros cuadrados (?:necesito|son|hay) en total\\s*[?!.]?\\s*$");
    private static final Pattern WALL_START = Pattern.compile(
        "(?iu)^\\s*(?:para tres paredes\\s*:|hay tres paredes de\\b|tres paredes de\\b)");
    private static final Pattern WALL_COMPACT = Pattern.compile(
        "(?iu)^\\s*para tres paredes\\s*:\\s*anchos\\s+"
        + LENGTH_VALUE + "(?:\\s*,\\s+|\\s*[x×]\\s*)" + LENGTH_VALUE
        + "(?:\\s+y\\s+|\\s*[x×]\\s*)" + LENGTH_VALUE
        + "\\s*(?:metros|m)\\b\\s*;\\s*altura\\s+" + LENGTH_VALUE
        + "\\s*(?:metros|m)\\b\\.?\\s*(?:no (?:cuentes|incluyas) el techo\\.?)?\\s*$");

    private static final String WORK_METERS = "(?:metros|m)\\b";
    private static final String WORK_DIM = "([0-9]{1,3}(?:[.,][0-9]{1,3})?)";
    private static final String WORK_SEPARATOR = "\\s*[,.;:]\\s*|\\s+";
    private static final Pattern WORK_REQUEST = Pattern.compile(
        "(?iu)^\\s*(?:(?:quiero\\s+)?pintar|tengo)\\s+(?:tres|3)\\s+paredes\\s+de\\s+[0-9]");
    private static final Pattern WORK_WALLS = Pattern.compile(
        "(?iu)^\\s*(?:(?:quiero\\s+)?pintar|tengo)\\s+(?:tres|3)\\s+paredes\\s+de\\s+"
        + WORK_DIM + "\\s*,\\s+" + WORK_DIM + "\\s+y\\s+" + WORK_DIM + "\\s*" + WORK_METERS
        + "\\s*,?\\s+con\\s+" + WORK_DIM + "\\s*" + WORK_METERS + "\\s+de\\s+(?:alto|altura)"
        + "(?:" + WORK_SEPARATOR + ")(?:(sin descontar huecos)|descuenta\\s+una puerta de\\s+"
        + WORK_DIM + "\\s*[x×]\\s*" + WORK_DIM + "\\s*" + WORK_METERS + "\\s+y\\s+una ventana de\\s+"
        + WORK_DIM + "\\s*[x×]\\s*" + WORK_DIM + "\\s*" + WORK_METERS
        + ")\\s*[.!]?\\s*(?:¿?cu[aá]nto\\s+hay\\s+que\\s+pintar\\?)?\\s*$");

    private LocalTools() {}

    static String routeWithHistory(String input,List<String[]> recent) {
        String direct=route(input);
        if(direct!=null||input==null)return direct;
        String work=workWalls(input);
        if(work!=null)return work;
        if(input.length()>160)return null;
        var area=WALL_AREA.matcher(input);
        if(area.matches())return wallArea(recent,area.group(1)!=null);
        String previousText=lastUserText(recent);
        if(WALL_CALLBACK.matcher(input).matches() && previousText!=null
            && previousText.length()<=195 && WALL_START.matcher(previousText).find())
            return wallArea(recent,false);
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


    private static String workWalls(String input) {
        if(input==null||input.length()>280||!WORK_REQUEST.matcher(input).find())return null;
        // A narrow calculator, not a way to interpret arbitrary measurements in prose.
        var m=WORK_WALLS.matcher(input);
        if(!m.matches())return "Para calcularlo con precisión, necesito las tres anchuras y la altura común en metros. Indica si quieres descontar una puerta y una ventana y sus medidas, o escribe «sin descontar huecos». No calculé la superficie.";
        BigDecimal[] walls={workDimension(m,1),workDimension(m,2),workDimension(m,3)};
        BigDecimal height=workDimension(m,4);
        if(height.signum()==0||walls[0].signum()==0||walls[1].signum()==0||walls[2].signum()==0)
            return "Las medidas de las paredes deben ser mayores que cero.";
        BigDecimal gross=walls[0].add(walls[1]).add(walls[2]).multiply(height);
        if(m.group(5)!=null)return "Superficie bruta: "+pretty(gross,true)+" m². No incluye techo ni descuenta huecos.";
        BigDecimal doorW=workDimension(m,6),doorH=workDimension(m,7),winW=workDimension(m,8),winH=workDimension(m,9);
        BigDecimal widest=walls[0].max(walls[1]).max(walls[2]);
        BigDecimal net=gross.subtract(doorW.multiply(doorH)).subtract(winW.multiply(winH));
        if(doorW.signum()==0||doorH.signum()==0||winW.signum()==0||winH.signum()==0
                ||doorW.compareTo(widest)>0||winW.compareTo(widest)>0||doorH.compareTo(height)>0
                ||winH.compareTo(height)>0||net.signum()<=0)
            return "Los huecos no encajan con las dimensiones indicadas. Revisa las medidas; no calculé la superficie neta.";
        return "Superficie para pintar: "+pretty(net,true)+" m² (paredes: "+pretty(gross,true)
            +" m²; puerta: "+pretty(doorW.multiply(doorH),true)+" m²; ventana: "
            +pretty(winW.multiply(winH),true)+" m²). No incluye techo, pintura ni precio.";
    }

    private static BigDecimal workDimension(java.util.regex.Matcher m,int group) {
        return new BigDecimal(m.group(group).replace(',','.'));
    }

    private static String wallArea(List<String[]> recent, boolean numericOnly) {
        String missing = "Para calcular la superficie necesito los anchos y la altura común, en metros. "
            + "Por ejemplo: Hay tres paredes de 4 m, 6 m y 9 m de ancho, con 2 m de altura.";
        String last=lastUserText(recent);
        if(last==null||last.length()>195)return missing;
        var dimensions=WALL_DIMENSIONS.matcher(last);
        if(!dimensions.matches()){
            dimensions=WALL_COMPACT.matcher(last);
            if(!dimensions.matches())return missing;
        }
        BigDecimal[] meters=new BigDecimal[4];
        for(int i=0;i<meters.length;i++){
            meters[i]=new BigDecimal(dimensions.group(i+1).replace(',','.'));
            if(meters[i].signum()<=0)return missing;
        }
        String exact=pretty(meters[0].add(meters[1]).add(meters[2]).multiply(meters[3]),true)+" m²";
        if(numericOnly)return exact;
        return "(" + pretty(meters[0],true) + " + " + pretty(meters[1],true)
            + " + " + pretty(meters[2],true) + ") × " + pretty(meters[3],true)
            + " = " + exact + " de superficie bruta, sin incluir el techo ni descontar huecos.";
    }

    private static String lastUserText(List<String[]> recent) {
        if(recent==null||recent.isEmpty())return null;
        String[] last=recent.get(recent.size()-1);
        return last!=null&&last.length==2?last[0]:null;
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

        var root = SIMPLE_ROOT.matcher(raw);
        if (root.matches()) {
            BigDecimal operand = new BigDecimal(root.group(1).replace('−','-').replace(',','.'));
            if (operand.signum() < 0) return "No hay raíz cuadrada real de un número negativo.";
            BigDecimal result = operand.sqrt(MATH);
            if (result.multiply(result).compareTo(operand) == 0) return pretty(result, false);
            return "≈ " + pretty(result.setScale(10, RoundingMode.HALF_EVEN), true);
        }

        String lower = raw.toLowerCase(Locale.ROOT);
        if (lower.equals("/calcular")) return "Escribe, por ejemplo, /calcular (3+5)*2.";
        boolean numericOnly=false;
        String expression;
        if(lower.startsWith("/calcular ")) {
            expression=raw.substring("/calcular ".length()).trim();
        } else {
            var match=CALCULATE.matcher(raw);
            if (match.matches() && ARITHMETIC_SIGN.matcher(match.group(1)).find()) {
                expression=match.group(1).trim();
                numericOnly=match.group(2)!=null;
            } else {
                var inline=INLINE_CALCULATION.matcher(raw);
                if (inline.matches()) {
                    expression=inline.group(2).trim();
                    if (inline.group(1) == null && !UNAMBIGUOUS_BINARY.matcher(expression).find()) return null;
                    if (!ARITHMETIC_SIGN.matcher(expression).find()) return null;
                    numericOnly=inline.group(3)!=null;
                } else {
                    var colloquial=COLLOQUIAL_CALCULATION.matcher(raw);
                    if (!colloquial.matches()) return null;
                    expression=colloquial.group(1).trim();
                    if (!COLLOQUIAL_BINARY.matcher(expression).find()) return null;
                    numericOnly=colloquial.group(2)!=null;
                }
            }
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

