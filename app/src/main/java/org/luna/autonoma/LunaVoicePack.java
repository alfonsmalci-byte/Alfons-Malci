package org.luna.autonoma;

import java.util.List;
import java.util.Locale;

final class LunaVoicePack {
    enum State { INSTALLED, PENDING, DOWNLOADABLE, UNSUPPORTED }

    private LunaVoicePack() {}

    static State classify(String requested,List<String> installed,List<String> pending,List<String> supported) {
        if(matches(requested, installed))return State.INSTALLED;
        if(matches(requested, pending))return State.PENDING;
        if(matches(requested, supported))return State.DOWNLOADABLE;
        return State.UNSUPPORTED;
    }

    private static boolean matches(String requested,List<String> tags) {
        Locale target=Locale.forLanguageTag(requested);
        for(String tag:tags) {
            Locale available=Locale.forLanguageTag(tag.replace('_','-'));
            if(available.toLanguageTag().equalsIgnoreCase(target.toLanguageTag()))return true;
            if(available.getLanguage().equals(target.getLanguage()) &&
                    available.toLanguageTag().equals(available.getLanguage()))return true;
        }
        return false;
    }
}
