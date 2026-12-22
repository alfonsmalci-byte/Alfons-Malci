package org.luna.autonoma;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.TimeUnit;

/** Fixed synthetic requests through the actual Java plan route and pinned Linux engine. */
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
            "Dame dos formas de ordenar apuntes sin internet. Elige una y explica sus limitaciones.");
        int passed = 0;
        for (int i = 0; i < requests.size(); i++) {
            String request = requests.get(i);
            LunaPlanShape plan = LunaPlanShape.detect(request);
            if (plan == null) throw new AssertionError("Fixture must use plan route");
            int caseNumber = i + 1;
            int[] attempts = {0};
            String[] retainedOptions = {null};
            boolean valid;
            try {
                var result = LunaBrain.answer(request, List.of(), prompt -> {
                    if (++attempts[0] > 2) throw new AssertionError("Retry budget exceeded");
                    String reply = infer(args, prompt);
                    // Report only shape, even though every request in this probe is synthetic.
                    System.out.printf("LUNA_PLAN_SHAPE case=%d attempt=%d lines=%d chars=%d options=%b complete=%b decision_marker=%b contrast_marker=%b%n",
                        caseNumber, attempts[0], reply.strip().lines().count(), reply.length(),
                        plan.optionsOnly(reply) != null, plan.complete(reply),
                        java.util.regex.Pattern.compile("(?iu)\\b(elijo|elecci[oó]n|recomiendo|escojo)\\b").matcher(reply).find(),
                        java.util.regex.Pattern.compile("(?iu)\\b(desventajas?|contras?|limitaci[oó]n|limitaciones|pero|aunque)\\b").matcher(reply).find());
                    String cleanReply = reply.strip();
                    if (attempts[0] == 1) retainedOptions[0] = plan.optionsOnly(cleanReply);
                    String measured = attempts[0] == 2 && retainedOptions[0] != null
                        && !plan.complete(cleanReply) ? retainedOptions[0] + "\n" + cleanReply : cleanReply;
                    System.out.printf("LUNA_PLAN_VERDICT case=%d attempt=%d retained=%b verdict=%s%n",
                        caseNumber, attempts[0], attempts[0] == 2 && retainedOptions[0] != null,
                        plan.verdict(measured));
                    return reply;
                }, null);
                valid = result.route == LunaBrain.Route.LOCAL && plan.complete(result.text);
            } catch (IOException rejected) {
                if (rejected.getMessage() == null || !rejected.getMessage().contains("Conservé tu borrador")) {
                    throw rejected;
                }
                valid = false;
            }
            System.out.printf("LUNA_PINNED_PLAN case=%d attempts=%d format_valid=%b%n", i + 1, attempts[0], valid);
            if (valid) passed++;
        }
        System.out.printf("LUNA_PINNED_PLAN format_valid=%d/%d scope=linux_host%n", passed, requests.size());
        if (passed != requests.size()) throw new AssertionError("Pinned model failed plan format");
    }
}
