package org.luna.autonoma;

public final class LunaPlaybackTest {
    public static void main(String[] args) {
        LunaPlayback voice=new LunaPlayback();
        String interrupted=voice.begin(LunaPlayback.Kind.REPLY);
        check(voice.current(interrupted));
        voice.cancel();
        String test=voice.begin(LunaPlayback.Kind.TEST);
        check(!test.equals(interrupted)&&!voice.current(interrupted)&&voice.finish(interrupted)==null);
        check(voice.current(test)&&voice.finish(test)==LunaPlayback.Kind.TEST&&voice.finish(test)==null);
        String reply=voice.begin(LunaPlayback.Kind.REPLY);
        String newer=voice.begin(LunaPlayback.Kind.TEST);
        check(voice.finish(reply)==null&&voice.finish(newer)==LunaPlayback.Kind.TEST);
        check(voice.finish(null)==null);
    }

    private static void check(boolean valid){if(!valid)throw new AssertionError();}
}
