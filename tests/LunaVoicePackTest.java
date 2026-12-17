package org.luna.autonoma;

import java.util.List;

public final class LunaVoicePackTest {
    public static void main(String[] args) {
        var empty=List.<String>of();
        check(LunaVoicePack.State.INSTALLED,List.of("es_ES"),List.of("es-ES"),List.of("es-ES"));
        check(LunaVoicePack.State.INSTALLED,List.of("es"),empty,empty);
        check(LunaVoicePack.State.PENDING,empty,List.of("es-ES"),List.of("es-ES"));
        check(LunaVoicePack.State.DOWNLOADABLE,List.of("es-MX"),empty,List.of("es-ES"));
        check(LunaVoicePack.State.UNSUPPORTED,empty,empty,List.of("es-MX","en-US"));
    }
    private static void check(LunaVoicePack.State expected,List<String> installed,List<String> pending,List<String> supported) {
        if(LunaVoicePack.classify("es-ES",installed,pending,supported)!=expected)throw new AssertionError(expected);
    }
}
