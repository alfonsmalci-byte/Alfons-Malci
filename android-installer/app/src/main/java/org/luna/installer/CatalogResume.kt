package org.luna.installer

import java.io.EOFException
import java.io.File
import java.io.FileInputStream
import java.io.InputStream
import java.io.RandomAccessFile
import java.nio.file.Files
import java.security.MessageDigest

/** QA-only bounded copy from a single authenticated catalog row. Does not install an APK. */
internal object CatalogResume {
    private const val BUFFER = 64 * 1024
    private val HEX = Regex("[0-9a-f]{64}")
    private class Invalid(message: String) : IllegalArgumentException(message)

    /** The outer transport must validate the response status and parse the exact Content-Range. */
    data class Source(val input: InputStream, val start: Long, val endExclusive: Long, val total: Long)

    @Synchronized
    fun copy(
        privateDir: File,
        authenticatedIdentity: String,
        expectedSize: Long,
        expectedHash: String,
        policyLimit: Long,
        source: (Long) -> Source,
        progress: (Long, Long) -> Unit = { _, _ -> }
    ): File {
        require(HEX.matches(authenticatedIdentity) && HEX.matches(expectedHash))
        require(policyLimit in 1..(512L * 1024 * 1024) && expectedSize in 1..policyLimit)
        require(privateDir.isDirectory)
        // The caller derives identity from the verified row, not from caller-controlled URLs.
        val part = File(privateDir, "luna-" + authenticatedIdentity + ".part")
        if (Files.isSymbolicLink(part.toPath()) || (part.exists() && !part.isFile))
            throw Invalid("El destino de la descarga no es un archivo privado válido.")
        try {
            var offset = part.length()
            if (offset > expectedSize) throw Invalid("La descarga parcial supera su tamaño autenticado.")
            if (offset < expectedSize) {
                val response = source(offset)
                response.input.use { input ->
                    val reset = response.start == 0L && offset > 0L
                    if (response.total != expectedSize || (response.start != offset && !reset) ||
                        response.endExclusive != expectedSize) {
                        throw Invalid("La respuesta no corresponde al tramo autenticado.")
                    }
                    if (reset) offset = 0
                    RandomAccessFile(part, "rw").use { file ->
                        if (reset) file.setLength(0)
                        file.seek(offset)
                        val buffer = ByteArray(BUFFER)
                        while (true) {
                            val count = input.read(buffer)
                            if (count < 0) break
                            if (count == 0) continue
                            if (count.toLong() > expectedSize - offset)
                                throw Invalid("La descarga supera el tamaño autenticado.")
                            file.write(buffer, 0, count)
                            offset += count
                            progress(offset, expectedSize)
                        }
                        file.fd.sync()
                    }
                    if (offset != expectedSize) throw EOFException("Descarga interrumpida; se conserva el tramo privado.")
                }
            }
            val digest = MessageDigest.getInstance("SHA-256")
            FileInputStream(part).use { stream ->
                val buffer = ByteArray(BUFFER)
                var total = 0L
                while (true) {
                    val count = stream.read(buffer)
                    if (count < 0) break
                    if (count == 0) continue
                    total += count
                    if (total > expectedSize) throw Invalid("El archivo temporal cambió.")
                    digest.update(buffer, 0, count)
                }
                if (total != expectedSize || digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) } != expectedHash)
                    throw Invalid("La huella del archivo descargado no coincide.")
            }
            // This private file is still not authorized for PackageInstaller. The caller must
            // independently verify APK identity, version and signer before creating a session.
            return part
        } catch (rejected: Invalid) {
            if (part.exists() && !part.delete()) throw java.io.IOException("No se pudo retirar la descarga rechazada.", rejected)
            throw rejected
        }
    }
}
