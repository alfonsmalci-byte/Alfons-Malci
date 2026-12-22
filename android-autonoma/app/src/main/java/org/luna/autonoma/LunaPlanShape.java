package org.luna.autonoma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Only validate requests that explicitly ask for options, a choice, and a downside. */
final class LunaPlanShape {
    private static final Pattern OPTIONS = Pattern.compile(
        "\\b(dos|tres|cuatro|cinco|[2-5])\\s+(?:opciones|formas|alternativas|propuestas|maneras|estrategias)\\b");
    private static final Pattern CHOOSE = Pattern.compile(
        "\\b(?:elige|escoge|selecciona|recomienda|cual elegirias|cual recomiendas)\\b");
    private static final Pattern DOWNSIDE = Pattern.compile(
        "\\b(?:desventajas?|inconvenientes?|contrapartidas?|contras?|limitaciones)\\b");
    private static final Pattern LABEL = Pattern.compile(
        "(?im)^\\h*(?:[-*]\\h+)?(?:\\*\\*)?([a-e1-5])[.):](?:\\*\\*)?\\h+");
    private static final Pattern VERDICT = Pattern.compile(
        "(?im)^\\h*(?:[-*]\\h+)?(?<headingBold>\\*\\*)?(?:elijo|elegiria|eleccion|escojo|recomiendo)\\h*:?\\h*"
        + "(?<labelBold>\\*\\*)?(?:(?:la\\h+)?opcion\\h+)?(?<label>[a-e1-5])\\b(?<closingBold>\\*\\*)?");
    private static final Pattern CONTRAST = Pattern.compile(
        "\\b(?:desventajas?|inconvenientes?|contrapartidas?|contras?|limitacion(?:es)?|pero|aunque|sin embargo|a costa de)\\b[\\s:;,]*");
    private final int count;
    private LunaPlanShape(int count) { this.count = count; }

    static LunaPlanShape detect(String user) {
        if (user == null || user.length() > 500) return null;
        String s = fold(user).strip();
        if (s.matches("(?s)^(?:traduce|copia|transcribe|repite|cita|define|que significa)\\b.*")
                || s.contains("«") || s.contains("\"") || s.indexOf(96) >= 0) return null;
        Matcher options = OPTIONS.matcher(s);
        if (!options.find() || !CHOOSE.matcher(s).find() || !DOWNSIDE.matcher(s).find()) return null;
        return new LunaPlanShape(switch (options.group(1)) {
            case "dos", "2" -> 2;
            case "tres", "3" -> 3;
            case "cuatro", "4" -> 4;
            default -> 5;
        });
    }

    private String fullPlanInstructions() {
        String labels = String.join(", ", List.of("A", "B", "C", "D", "E").subList(0, count));
        return "\nEscribe exactamente " + (count + 1) + " líneas, sin introducción. "
            + "Una opción breve por línea. Empieza cada línea de opción con su letra y un punto. "
            + "Usa estas letras en orden: " + labels + ". "
            + "Última línea: Elijo A porque [motivo concreto]; desventaja: [efecto concreto]. "
            + "Cambia A por la letra de la opción elegida y sustituye los corchetes por tu explicación.";
    }

    String firstPrompt(String user, List<String[]> recent) {
        return LunaContext.prompt(user + fullPlanInstructions(), recent);
    }

    String retryPrompt(String user, List<String[]> recent, String options) {
        if (options == null) return LunaContext.prompt(user + "\nReescribe el plan completo."
            + fullPlanInstructions(), recent);
        return "Opciones:\n" + options + "\n"
            + "Devuelve una sola línea en español con la letra o el número de una de esas opciones. "
            + "Escribe primero el motivo y después un efecto concreto. No repitas la lista.\n"
            + "Formato: Elijo [etiqueta] porque [motivo]; desventaja: [efecto concreto]. "
            + "Sustituye los corchetes por tu respuesta.";
    }

    /** Return existing options safe to retain, not a purported semantic evaluation. */
    String optionsOnly(String reply) {
        if (reply == null || reply.length() > 2600) return null;
        Matcher decision = VERDICT.matcher(fold(reply));
        return optionsBlock(decision.find() ? reply.substring(0, decision.start()) : reply);
    }

    boolean complete(String reply) {
        if (reply == null || reply.length() > 2600) return false;
        String s = fold(reply);
        Matcher verdict = VERDICT.matcher(s);
        if (!verdict.find()) return false;
        boolean headingBold = verdict.group("headingBold") != null;
        boolean labelBold = verdict.group("labelBold") != null;
        boolean closingBold = verdict.group("closingBold") != null;
        if ((headingBold && labelBold) || (headingBold || labelBold) != closingBold) return false;
        char selected = verdict.group("label").charAt(0);
        int choice = index(selected);
        String options = optionsBlock(reply.substring(0, verdict.start()));
        if (choice >= count || options == null) return false;
        Matcher labels = LABEL.matcher(options);
        if (!labels.find() || (Character.toLowerCase(labels.group(1).charAt(0)) >= 'a') != (selected >= 'a')) return false;
        String part = s.substring(verdict.end()).strip();
        if (part.contains("\n") || !part.matches("(?s).*\\b(?:porque|ya que|por)\\s+.+")) return false;
        Matcher downside = CONTRAST.matcher(part);
        if (!downside.find()) return false;
        String consequence = part.substring(downside.end()).strip();
        String reason = part.substring(0, downside.start()).strip();
        return reason.matches("(?s)^(?:porque|ya que|por)\\s+.+") && words(reason) >= 3 && words(consequence) >= 3
            && !consequence.matches("(?:no tiene|no hay)\\s+.*") && part.matches("(?s).*[.!?]$");
    }

    private String optionsBlock(String reply) {
        String body = reply.strip();
        Matcher m = LABEL.matcher(body);
        var starts = new ArrayList<Integer>();
        var ends = new ArrayList<Integer>();
        boolean letters = false;
        while (m.find()) {
            char label = Character.toLowerCase(m.group(1).charAt(0));
            if (starts.isEmpty()) letters = label >= 'a';
            if ((label >= 'a') != letters || index(label) != starts.size()) return null;
            starts.add(m.start());
            ends.add(m.end());
        }
        if (starts.size() != count || starts.get(0) != 0) return null;
        var seen = new HashSet<String>();
        for (int i = 0; i < count; i++) {
            String entry = body.substring(ends.get(i), i + 1 == count ? body.length() : starts.get(i+1)).strip();
            if (entry.length() > 200 || entry.contains("\n") || words(entry) < 4
                    || !seen.add(fold(entry).replaceAll("[^\\p{L}\\p{N}]+", " ").strip())) return null;
        }
        return body;
    }

    private static int index(char c) { return c >= 'a' ? c-'a' : c-'1'; }

    private static int words(String s) {
        return s.strip().isEmpty() ? 0 : s.strip().split("\\s+").length;
    }

    // Preserve UTF-16 indices while looking for markers in ordinary Spanish.
    private static String fold(String s) {
        StringBuilder out = new StringBuilder(s.length());
        for (int i=0; i<s.length(); i++) {
            char c = Character.toLowerCase(s.charAt(i));
            out.append(switch(c) {
                case 'á' -> 'a'; case 'é' -> 'e'; case 'í' -> 'i';
                case 'ó' -> 'o'; case 'ú', 'ü' -> 'u'; default -> c;
            });
        }
        return out.toString();
    }
}
