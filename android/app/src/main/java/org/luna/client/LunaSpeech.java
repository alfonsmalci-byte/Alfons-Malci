package org.luna.client;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Tracks Android callbacks for one utterance batch, on the UI thread only. */
final class LunaSpeech {
    private final Set<String> pending = new HashSet<>();
    private long sequence;

    List<String> begin(int count) {
        cancel();
        ++sequence;
        List<String> ids = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            String id = "luna-" + sequence + "-" + i;
            pending.add(id);
            ids.add(id);
        }
        return ids;
    }

    boolean contains(String id) { return pending.contains(id); }

    boolean done(String id) {
        return pending.remove(id) && pending.isEmpty();
    }

    boolean fail(String id) {
        if (!contains(id)) return false;
        cancel();
        return true;
    }

    boolean active() { return !pending.isEmpty(); }
    void cancel() { pending.clear(); }
}
