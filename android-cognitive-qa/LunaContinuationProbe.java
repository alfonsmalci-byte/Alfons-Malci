package org.luna.autonoma;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.Arrays;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/** Only fixed synthetic inputs; host inference uses the same pinned model and Java guards. */
public final class LunaContinuationProbe {
    record Scene(String id, String first, String next, Set<String> initialFacts,
                 Set<String> expected, Pattern change) {}
    record Verdict(boolean initial, boolean saved, boolean facts, boolean action,
                   boolean fresh, int attempts, String failure) {
        boolean pass() { return initial && saved && facts && action && fresh; }
    }

    private static String fold(String s) {
        return Normalizer.normalize(s.toLowerCase(Locale.ROOT),Normalizer.Form.NFD)
            .replaceAll("\\p{M}+", "");
    }

    private static Set<String> words(String normalized) {
        return new HashSet<>(Arrays.asList(normalized.split("[^\\p{L}\\p{N}]+")));
    }

    private static String real(String[] args, String input) throws Exception {
        Process process = new ProcessBuilder(args[0],args[1])
            .redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try {
            try (var pipe = process.getOutputStream()) {
                pipe.write(input.getBytes(StandardCharsets.UTF_8));
            }
            if (!process.waitFor(45, TimeUnit.SECONDS)) throw new IllegalStateException("Pinned host engine timed out");
            if (process.exitValue()!=0) throw new IllegalStateException("Pinned host engine failed");
            return new String(process.getInputStream().readNBytes(8193), StandardCharsets.UTF_8);
        } finally {
            if (process.isAlive()) process.destroyForcibly();
        }
    }

    private static String variant(String style, Scene scene, String priorAnswer) {
        return switch(style) {
            case "current_first" -> scene.next
                + "\nPara continuar, usa estos detalles de la historia: «" + scene.first
                + "»\nÚltimo acontecimiento: «" + priorAnswer + "»\nEmpieza en el nuevo lugar o acontecimiento.";
            case "one_next_event" -> "Escribe un acontecimiento NUEVO, en una sola frase de la historia.\n"
                + "Personajes y detalles anteriores: «" + scene.first + "»\n"
                + "Punto de partida, no lo repitas: «" + priorAnswer + "»\n"
                + "La frase nueva debe cumplir esto: " + scene.next;
            default -> throw new IllegalArgumentException("Invalid fixture style");
        };
    }

    private static Verdict check(Scene scene, String previous, String response, int attempts, String failure) {
        boolean initial = words(fold(previous)).containsAll(scene.initialFacts);
        if (response==null) return new Verdict(initial,false,false,false,false,attempts,failure);
        String out = fold(response).strip();
        boolean facts = words(out).containsAll(scene.expected);
        boolean action = scene.change.matcher(out).find();
        boolean fresh = !fold(previous).strip().equals(out) && !fold(scene.next).strip().equals(out)
                     && !out.contains("conserva el nombre") && !out.contains("continua esa historia")
                     && !out.contains("escribe un acontecimiento");
        return new Verdict(initial,true,facts,action,fresh,attempts,failure);
    }

    private static void report(Scene scene, String style, Verdict v) {
        System.out.printf(Locale.ROOT,
            "LUNA_HOST_CONTINUATION scene=%s style=%s initial=%b saved=%b facts=%b action=%b fresh=%b attempts=%d failure=%s pass=%b%n",
            scene.id,style,v.initial,v.saved,v.facts,v.action,v.fresh,v.attempts,v.failure,v.pass());
    }

    private static Verdict assess(Scene scene, String style, String priorAnswer, String firstAttempt,
                                  List<String[]> history, String[] args, List<String> capture) throws Exception {
        int[] calls = {0};
        String response = null;
        String failure = "none";
        try {
            var result = LunaBrain.answer(scene.next,history,prompt -> {
                int n = ++calls[0];
                if (n==1 && firstAttempt!=null) return firstAttempt; // same real first generation across alternatives
                String input = n==2 && !style.equals("baseline") ? variant(style,scene,priorAnswer) : prompt;
                String raw = real(args,input);
                if (n==1) capture.add(raw);
                return raw;
            },null);
            if(result.route!=LunaBrain.Route.LOCAL) throw new IllegalStateException("Expected neural route");
            response = result.text;
        } catch(IOException e) {
            failure = switch(e.getMessage()) {
                case "El modelo copió tu solicitud. Conservé tu borrador." -> "copy";
                case "El modelo no respondió a tu pregunta. Conservé tu borrador." -> "unresponsive";
                case "El motor no devolvió texto. Conservé tu borrador." -> "empty";
                default -> throw new IllegalStateException("Unexpected guard outcome");
            };
        }
        return check(scene,priorAnswer,response,calls[0],failure);
    }

    public static void main(String[] args) throws Exception {
        List<Scene> scenes=List.of(
            new Scene("river","Escribe una frase corta donde una linterna azul ayude a una nina llamada Elira. No expliques nada mas.",
                "Continua esa historia con una frase nueva. Conserva el nombre y el color y pon la escena junto al rio.",
                Set.of("elira","linterna","azul"),Set.of("elira","linterna","azul","rio"),
                Pattern.compile("\\b(?:junto al|al lado del|orilla del|hasta el|cruzo el|atraveso el|en el) rio\\b")),
            new Scene("snow","Escribe una frase sobre Nara que guarda una brújula roja en un patio.",
                "Sigue con esa escena: Nara descubre huellas en la nieve. Conserva su brújula y describe lo que descubre.",
                Set.of("nara","brujula"),Set.of("nara","brujula","huellas","nieve"),
                Pattern.compile("\\b(?:vio|descubrio|encontro|observo|noto|diviso)\\b")),
            new Scene("bridge","Cuenta en una frase que Dori lleva un paraguas verde a una plaza.",
                "Continúa esa narración con una frase nueva: Dori abre el paraguas verde bajo el puente.",
                Set.of("dori","paraguas","verde"),Set.of("dori","paraguas","verde","puente"),
                Pattern.compile("\\b(?:abrio|abre|desplego)\\b"))
        );
        List<String[]> earlier=List.<String[]>of(new String[]{"Calcula 6+7","13"});
        for(Scene scene : scenes) {
            var first=LunaBrain.answer(scene.first,earlier,prompt -> real(args,prompt),null);
            if(first.route!=LunaBrain.Route.LOCAL) throw new IllegalStateException("Expected neural first turn");
            var turns=new ArrayList<>(earlier);
            turns.add(new String[]{scene.first,first.text});
            var capture=new ArrayList<String>(1);
            Verdict base=assess(scene,"baseline",first.text,null,turns,args,capture);
            report(scene,"baseline",base);
            String replay = base.attempts==2 && capture.size()==1 ? capture.get(0) : first.text;
            if(base.attempts!=2 || capture.size()!=1) {
                // A separate controlled trigger still compares the alternative inputs;
                // it does not claim that uncontrolled host inference needed a retry.
                report(scene,"baseline_forced_repeat",
                    assess(scene,"baseline",first.text,replay,turns,args,new ArrayList<>()));
            }
            String prefix=base.attempts==2&&capture.size()==1 ? "" : "forced_repeat_";
            for(String style : List.of("current_first","one_next_event"))
                report(scene,prefix+style,assess(scene,style,first.text,replay,turns,args,new ArrayList<>()));
        }
    }
}
