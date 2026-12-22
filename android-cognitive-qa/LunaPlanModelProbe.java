package org.luna.autonoma;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.TimeUnit;

/** Fixed synthetic requests through the Java plan validator and pinned Linux engine. */
public final class LunaPlanModelProbe {
    private static String infer(String[] args, String prompt) throws Exception {
        Process process = new ProcessBuilder(args[0], args[1])
            .redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try {
            try (var input = process.getOutputStream()) {
                input.write(prompt.getBytes(StandardCharsets.UTF_8));
            }
            if (!process.waitFor(60, TimeUnit.SECONDS) || process.exitValue() != 0) {
                throw new IllegalStateException("Pinned engine did not complete");
            }
            return new String(process.getInputStream().readNBytes(8193), StandardCharsets.UTF_8);
        } finally {
            if (process.isAlive()) process.destroyForcibly();
        }
    }

    public static void main(String[] args) throws Exception {
        List<String> requests = List.of(
            "Dame dos opciones para reducir el uso de batería del móvil. Elige una y explica su contra.",
            "Dame dos formas de ordenar apuntes sin internet. Elige una y explica sus limitaciones.",
            "Dame tres alternativas para organizar una biblioteca pequeña. Escoge una y explica su inconveniente.",
            "Dame dos opciones para preparar una comida sin horno. Recomienda una y explica su desventaja.");
        int passed = 0;
        for (int i = 0; i < requests.size(); i++) {
            String request = requests.get(i);
            LunaPlanShape plan = LunaPlanShape.detect(request);
            if (plan == null) throw new AssertionError("Fixture must use plan route");
            String first = infer(args, request + "\nEntrega solo la lista de opciones, una opción por línea. "
                + "Numera cada línea como 1., 2., etc. No incluyas todavía la elección ni explicaciones adicionales.");
            String options = plan.optionsOnly(first);
            int attempts = 1;
            boolean valid = false;
            if (options != null) {
                String decision = infer(args, plan.retryPrompt(request, List.of(), options)).strip();
                attempts++;
                var verdict = plan.verdict(options + "\n" + decision);
                valid = verdict == LunaPlanShape.Verdict.COMPLETE;
                System.out.printf("LUNA_PLAN_VERDICT case=%d verdict=%s%n", i + 1, verdict);
            }
            System.out.printf("LUNA_PINNED_PLAN case=%d attempts=%d options=%b format_valid=%b%n",
                i + 1, attempts, options != null, valid);
            if (valid) passed++;
        }
        System.out.printf("LUNA_PINNED_PLAN format_valid=%d/%d scope=linux_host%n", passed, requests.size());
        if (passed != requests.size()) throw new AssertionError("Pinned model failed plan format");
    }
}
