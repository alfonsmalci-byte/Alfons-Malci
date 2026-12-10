package org.luna.autonoma;

import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;

import java.util.ArrayList;
import java.util.function.Consumer;

final class LunaDictation {
    private final Context context;
    private final Consumer<String> status;
    private final Consumer<String> result;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Runnable timeout = () -> fail("Se agotó la espera del dictado local.");
    private SpeechRecognizer recognizer;

    LunaDictation(Context context, Consumer<String> status, Consumer<String> result) {
        this.context = context;
        this.status = status;
        this.result = result;
    }

    boolean available() {
        return Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
                SpeechRecognizer.isOnDeviceRecognitionAvailable(context);
    }

    boolean active() { return recognizer != null; }

    void start() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || !available()) return;
        stop();
        try {
            SpeechRecognizer session = SpeechRecognizer.createOnDeviceSpeechRecognizer(context);
            recognizer = session;
            session.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(Bundle params) {
                    if (recognizer == session) status.accept("Escuchando en español…");
                }

                @Override public void onResults(Bundle data) {
                    if (recognizer != session) return;
                    ArrayList<String> matches = data == null ? null :
                            data.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    stop();
                    String text = matches == null || matches.isEmpty() ? "" : matches.get(0);
                    if (text == null || text.trim().isEmpty()) {
                        status.accept("No se reconoció texto.");
                    } else {
                        result.accept(text.trim());
                    }
                }

                @Override public void onError(int error) {
                    if (recognizer != session) return;
                    switch (error) {
                        case SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED:
                        case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                            fail("El modelo de español sin conexión no está disponible.");
                            break;
                        case SpeechRecognizer.ERROR_NO_MATCH:
                        case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                            fail("No se reconoció texto.");
                            break;
                        default:
                            fail("Android no pudo completar el dictado local.");
                    }
                }

                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float value) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {}
                @Override public void onPartialResults(Bundle data) {}
                @Override public void onEvent(int type, Bundle data) {}
            });
            Intent config = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-ES")
                    .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
                    .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
                    .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            status.accept("Preparando el micrófono…");
            ui.postDelayed(timeout, 20_000);
            session.startListening(config);
        } catch (RuntimeException error) {
            fail("No se pudo iniciar el dictado local.");
        }
    }

    void stop() {
        ui.removeCallbacks(timeout);
        SpeechRecognizer session = recognizer;
        recognizer = null;
        if (session != null) session.destroy();
    }

    private void fail(String message) {
        stop();
        status.accept(message);
    }
}
