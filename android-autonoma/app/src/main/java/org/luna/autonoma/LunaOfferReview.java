package org.luna.autonoma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Bounded review for a structured offer. Never writes or publishes a draft. */
final class LunaOfferReview {
    record Decision(String original, String candidate, List<String> citations) {
        boolean hasSuggestion() { return candidate != null; }
    }

    private LunaOfferReview() {}

    // The approved sentence and unsupported spans must be supplied from verified facts,
    // never taken from the proposed review. A passing result is a suggestion, not approval.
    static Decision review(String original, String approvedSentence, Set<String> unsupported, String output) {
        Decision rejected = new Decision(original, null, List.of());
        if (original == null || original.isBlank() || original.length() > 4000
                || approvedSentence == null || approvedSentence.isBlank() || approvedSentence.length() > 500
                || unsupported == null || unsupported.isEmpty() || unsupported.size() > 12
                || output == null || output.length() > 4000) return rejected;
        String[] lines = output.strip().split("\\R", -1);
        if (lines.length != 2 || !lines[0].startsWith("TEKST:") || !lines[1].startsWith("CITIME:")) return rejected;
        String candidate = lines[0].substring(6).strip();
        if (!approvedSentence.equals(candidate)) return rejected;
        String[] quotes = lines[1].substring(7).split("\\|", -1);
        if (quotes.length != unsupported.size()) return rejected;
        List<String> evidence = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (String raw : quotes) {
            String quote = raw.strip();
            if (quote.isEmpty() || !original.contains(quote) || candidate.contains(quote)
                    || !unsupported.contains(quote) || !seen.add(quote)) return rejected;
            evidence.add(quote);
        }
        return new Decision(original, candidate, List.copyOf(evidence));
    }
}
