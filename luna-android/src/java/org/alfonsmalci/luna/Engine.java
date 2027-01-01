package org.alfonsmalci.luna;

import java.io.IOException;
import java.nio.charset.StandardCharsets;

final class Engine {
    static { System.loadLibrary("luna"); }
    static native long start();
    static native void cancel(long request);
    private static native byte[] generate(byte[] path, byte[] history, byte[] input, int threads, int tokens, long request)
        throws IOException;

    static String answer(String path, String history, String input, int threads, int tokens, long request) throws IOException {
        return new String(generate(utf8(path), utf8(history), utf8(input), threads, tokens, request), StandardCharsets.UTF_8);
    }

    private static byte[] utf8(String value) { return value.getBytes(StandardCharsets.UTF_8); }
}
