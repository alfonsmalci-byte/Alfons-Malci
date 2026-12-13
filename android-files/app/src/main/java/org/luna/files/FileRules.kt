package org.luna.files

import java.io.InputStream
import java.io.OutputStream
import java.security.MessageDigest
import java.text.Normalizer
import java.util.Locale

internal class FileProblem(message: String): IllegalArgumentException(message)
internal fun stop(message: String): Nothing = throw FileProblem(message)
internal const val MAX_COPY = 128L * 1024 * 1024
internal const val MAX_SNAPSHOT = 64L * 1024 * 1024
internal const val MAX_VAULT = 192L * 1024 * 1024
internal const val MAX_DUPLICATE_FILE = 32L * 1024 * 1024
internal const val MAX_DUPLICATE_TOTAL = 96L * 1024 * 1024
internal const val MAX_SCAN = 320
internal const val MAX_DEPTH = 6
internal const val RAW = "application/octet-stream"
internal const val FOLDER = "vnd.android.document/directory"

internal enum class Category(val label: String) {
    ALL("Todo"), DOC("Documentos"), IMAGE("Imágenes"), VIDEO("Vídeo"), APK("APK"),
    ZIP("ZIP"), MODEL("Modelos"), OTHER("Otros")
}

internal fun fold(value: String): String =
    Normalizer.normalize(value, Normalizer.Form.NFC).lowercase(Locale.ROOT)

internal fun extension(name: String): String = fold(name.substringAfterLast('.', ""))
internal fun category(name: String, mime: String): Category = when (extension(name)) {
    "apk" -> Category.APK
    "zip", "rar", "7z", "tar", "gz" -> Category.ZIP
    "gguf", "litertlm", "onnx", "tflite", "safetensors" -> Category.MODEL
    "pdf", "txt", "md", "csv", "rtf", "doc", "docx", "xls", "xlsx", "odt", "ods", "epub", "ppt", "pptx", "json" -> Category.DOC
    "jpg", "jpeg", "png", "webp", "heic", "gif", "avif", "svg", "bmp", "tiff" -> Category.IMAGE
    "mp4", "mov", "mkv", "webm", "avi", "3gp", "m4v" -> Category.VIDEO
    else -> when {
        mime.startsWith("image/") -> Category.IMAGE
        mime.startsWith("video/") -> Category.VIDEO
        mime.startsWith("text/") || mime == "application/pdf" -> Category.DOC
        mime == "application/vnd.android.package-archive" -> Category.APK
        mime == "application/zip" -> Category.ZIP
        else -> Category.OTHER
    }
}

internal fun safeName(value: String): String {
    val name = Normalizer.normalize(value, Normalizer.Form.NFC)
    if (name.isBlank() || name != name.trim() || name.length > 120 || name == "." || name == ".." ||
        name.any { it == '/' || it == '\\' || it.isISOControl() || Character.getType(it) == Character.FORMAT.toInt() })
        stop("Nombre no permitido. Usa entre 1 y 120 caracteres sin barras ni espacios exteriores.")
    return name
}

internal data class Fingerprint(val bytes: Long, val sha: String)

internal fun hex(bytes: ByteArray): String = bytes.joinToString("") { "%02x".format(it.toInt() and 255) }

internal fun fingerprint(input: InputStream, limit: Long, target: OutputStream? = null,
                         progress: (Long) -> Unit = {}): Fingerprint {
    if (limit < 0) stop("Se agotó el límite de lectura.")
    val digest = MessageDigest.getInstance("SHA-256")
    val buffer = ByteArray(64 * 1024)
    var total = 0L
    while (true) {
        val remaining = limit - total
        val toRead = if (remaining >= buffer.size.toLong()) buffer.size else remaining.toInt() + 1
        val n = input.read(buffer, 0, toRead)
        if (n < 0) break
        if (n == 0) continue
        total += n
        if (total > limit) stop("El archivo supera el límite seguro de esta operación.")
        digest.update(buffer, 0, n)
        target?.write(buffer, 0, n)
        progress(total)
    }
    return Fingerprint(total, hex(digest.digest()))
}

internal fun groupDuplicates(list: List<Pair<String, Fingerprint>>): List<List<String>> =
    list.groupBy({ it.second }, { it.first }).values.filter { it.size > 1 }
