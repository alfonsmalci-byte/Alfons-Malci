package org.luna.autonoma;

import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.RecognitionSupport;
import android.speech.RecognitionSupportCallback;
import android.speech.SpeechRecognizer;

import java.util.ArrayList;
import java.util.function.Consumer;

final class LunaDictation {
    private final Context context;
    private final Consumer<String> status;
    private final Consumer<String> result;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Runnable timeout = () -> fail("Se agotó la espera del dictado local.");
    private static final String LANGUAGE = "es-ES";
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
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || !available()) {
            status.accept("Android no ofrece dictado en el dispositivo.");
            return;
        }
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
                            fail("Este reconocedor no admite el español de España sin conexión.");
                            break;
                        case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                            fail("El paquete de español para dictado local no está instalado.");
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
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE, LANGUAGE)
                    .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
                    .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
                    .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            status.accept("Comprobando el paquete de español sin conexión…");
            ui.postDelayed(timeout, 8_000);
            session.checkRecognitionSupport(config, ui::post, new RecognitionSupportCallback() {
                private boolean handled;

                @Override public void onSupportResult(RecognitionSupport support) {
                    if (handled || recognizer != session) return;
                    handled = true;
                    switch (LunaVoicePack.classify(LANGUAGE, support.getInstalledOnDeviceLanguages(),
                                support.getPendingOnDeviceLanguages(), support.getSupportedOnDeviceLanguages())) {
                        case INSTALLED -> listen(session, config);
                        case PENDING -> fail("Android aún está preparando el paquete de español.");
                        case DOWNLOADABLE -> fail("Falta instalar el paquete de español para dictar sin conexión.");
                        case UNSUPPORTED -> fail("Este reconocedor no anuncia español de España sin conexión.");
                    }
                }

                @Override public void onError(int error) {
                    if (handled || recognizer != session) return;
                    handled = true;
                    switch (error) {
                        case SpeechRecognizer.ERROR_CANNOT_CHECK_SUPPORT:
                            // An older recognizer may still support the exact local intent.
                            listen(session, config);
                            break;
                        case SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED:
                            fail("Este reconocedor no admite el español de España sin conexión.");
                            break;
                        case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                            fail("El paquete de español para dictado local no está instalado.");
                            break;
                        default:
                            fail("Android no pudo comprobar el paquete de dictado local.");
                    }
                }
            });
        } catch (RuntimeException error) {
            fail("No se pudo iniciar el dictado local.");
        }
    }

    private void listen(SpeechRecognizer session, Intent config) {
        if (recognizer != session) return;
        ui.removeCallbacks(timeout);
        status.accept("Preparando el micrófono local…");
        ui.postDelayed(timeout, 20_000);
        try {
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
