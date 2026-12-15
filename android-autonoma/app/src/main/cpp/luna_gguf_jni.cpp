#include "luna_gguf.hpp"
#include <jni.h>
#include <cstdint>
#include <new>
#include <stdexcept>

namespace {
std::atomic_bool *flag(jlong ptr) {
    return reinterpret_cast<std::atomic_bool *>(static_cast<intptr_t>(ptr));
}
void fail(JNIEnv *env, const char *why) {
    if (env->ExceptionCheck()) return;
    if (const auto ex = env->FindClass("java/io/IOException")) env->ThrowNew(ex, why);
}
}

extern "C" JNIEXPORT jlong JNICALL
Java_org_luna_autonoma_BundledGguf_newFlag(JNIEnv *env, jclass) {
    const auto ptr = new (std::nothrow) std::atomic_bool(false);
    if (!ptr) { fail(env, "No hay memoria para preparar la generacion."); return 0; }
    return static_cast<jlong>(reinterpret_cast<intptr_t>(ptr));
}

extern "C" JNIEXPORT void JNICALL
Java_org_luna_autonoma_BundledGguf_stopFlag(JNIEnv *, jclass, jlong ptr) {
    if (ptr) flag(ptr)->store(true, std::memory_order_relaxed);
}

extern "C" JNIEXPORT void JNICALL
Java_org_luna_autonoma_BundledGguf_releaseFlag(JNIEnv *, jclass, jlong ptr) {
    delete flag(ptr);
}

extern "C" JNIEXPORT jbyteArray JNICALL
Java_org_luna_autonoma_BundledGguf_run(JNIEnv *env, jclass, jstring location, jbyteArray input,
                                     jint threads, jlong ptr, jboolean traceQa) {
    if (!ptr || !location || !input || env->GetArrayLength(input) > 10000) {
        fail(env, "Entrada GGUF no valida."); return nullptr;
    }
    const char *location_utf = env->GetStringUTFChars(location, nullptr);
    if (!location_utf) return nullptr;
    try {
        std::string path(location_utf);
        env->ReleaseStringUTFChars(location, location_utf);
        location_utf = nullptr;
        std::string prompt(env->GetArrayLength(input), '\0');
        env->GetByteArrayRegion(input, 0, static_cast<jsize>(prompt.size()),
                                reinterpret_cast<jbyte *>(prompt.data()));
        if (env->ExceptionCheck()) return nullptr;
        const auto out = luna_generate(path, prompt, threads, *flag(ptr), traceQa == JNI_TRUE);
        auto bytes = env->NewByteArray(static_cast<jsize>(out.size()));
        if (bytes && !out.empty()) env->SetByteArrayRegion(bytes, 0, static_cast<jsize>(out.size()),
                                                           reinterpret_cast<const jbyte *>(out.data()));
        return bytes;
    } catch (const std::bad_alloc &) {
        fail(env, "RAM insuficiente para ejecutar el modelo incluido.");
    } catch (const std::runtime_error &why) {
        fail(env, why.what());
    } catch (...) {
        fail(env, "La inferencia GGUF se detuvo.");
    }
    if (location_utf) env->ReleaseStringUTFChars(location, location_utf);
    return nullptr;
}

extern "C" JNIEXPORT jbyteArray JNICALL
Java_org_luna_autonoma_BundledGguf_runAssetQa(JNIEnv *env, jclass, jint fd, jlong start,
    jlong size, jbyteArray input, jint threads, jlong ptr, jboolean traceQa) {
    if (!ptr || !input || env->GetArrayLength(input) > 10000) {
        fail(env, "Entrada GGUF no valida."); return nullptr;
    }
    try {
        std::string prompt(env->GetArrayLength(input), '\0');
        env->GetByteArrayRegion(input, 0, static_cast<jsize>(prompt.size()),
                                reinterpret_cast<jbyte *>(prompt.data()));
        if (env->ExceptionCheck()) return nullptr;
        const auto out = luna_qa_generate_descriptor(fd, start, size, prompt, threads, *flag(ptr), traceQa == JNI_TRUE);
        auto bytes = env->NewByteArray(static_cast<jsize>(out.size()));
        if (bytes && !out.empty()) env->SetByteArrayRegion(bytes, 0, static_cast<jsize>(out.size()),
                                                           reinterpret_cast<const jbyte *>(out.data()));
        return bytes;
    } catch (const std::bad_alloc &) {
        fail(env, "RAM insuficiente para ejecutar el modelo incluido.");
    } catch (const std::runtime_error &why) {
        fail(env, why.what());
    } catch (...) {
        fail(env, "La prueba de inferencia GGUF se detuvo.");
    }
    return nullptr;
}
