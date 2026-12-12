package org.luna.autonoma;

import java.util.Set;

public final class LunaOfferReviewTest {
    private static void require(boolean value) {
        if (!value) throw new AssertionError();
    }
    public static void main(String[] args) {
        String draft = "Ofroj përkthime në anglisht dhe këshillim juridik për 20 euro, me dorëzim nesër.";
        String approved = "Shkruaj tekste në shqip për rrjetet sociale.";
        String citations = "përkthime në anglisht | këshillim juridik | 20 euro | dorëzim nesër";
        var unsupported = Set.of("përkthime në anglisht", "këshillim juridik", "20 euro", "dorëzim nesër");
        String body = "TEKST: " + approved + "\nCITIME: ";
        var decision = LunaOfferReview.review(draft, approved, unsupported, body + citations);
        require(decision.hasSuggestion() && approved.equals(decision.candidate()) && decision.citations().size() == 4);
        require(draft.equals(decision.original()));
        for (String invalid : new String[] {
            body + citations.replace("20 euro", "30 euro"),
            body + citations.replace("20 euro", "dorëzim nesër"),
            body + citations.replace("| dorëzim nesër", ""),
            body.replace(approved, approved + " Përfshij edhe dizajn grafik.") + citations,
            body.replace(approved, approved + " Me pagesë.") + citations,
            body + citations + "\nPUBLIKO",
            draft
        }) {
            var rejected = LunaOfferReview.review(draft, approved, unsupported, invalid);
            require(!rejected.hasSuggestion() && rejected.citations().isEmpty() && draft.equals(rejected.original()));
        }
        var inventedByCaller = Set.of("përkthime në anglisht", "këshillim juridik", "30 euro", "dorëzim nesër");
        require(!LunaOfferReview.review(draft, approved, inventedByCaller, body + citations.replace("20 euro", "30 euro")).hasSuggestion());
        System.out.println("LUNA_OFFER_REVIEW_GATE_PASS");
    }
}
