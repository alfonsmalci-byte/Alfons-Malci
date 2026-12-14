package org.luna.installer

import java.io.File
import java.io.IOException
import java.nio.file.Files
import java.nio.file.StandardCopyOption

/** One bounded, disposable, app-owned APK; never installs or reads user Downloads. */
internal object CatalogRetry {
    const val MAX_AGE_MS = 2L * 60 * 60 * 1000
    private const val DIRECTORY = "luna-large-retry"
    private val NAME = Regex("luna-([1-9][0-9]{0,9})-([0-9a-f]{64})[.]apk")
    private val KEY = Regex("[0-9a-f]{64}")

    private fun directory(cache: File): File {
        val dir = File(cache, DIRECTORY)
        if (Files.isSymbolicLink(dir.toPath()) || (!dir.isDirectory && !dir.mkdir()))
            throw IOException("No se pudo preparar la caché privada de Luna.")
        return dir
    }

    private fun managed(dir: File): List<File> = dir.listFiles()?.filter {
        NAME.matches(it.name) && !Files.isSymbolicLink(it.toPath()) && it.isFile
    } ?: throw IOException("No se pudo leer la caché privada de Luna.")

    @Synchronized
    fun slot(cache: File, code: Long, identity: String, now: Long): File {
        require(code in 1..Int.MAX_VALUE.toLong() && KEY.matches(identity))
        val dir = directory(cache)
        val current = File(dir, "luna-" + code + "-" + identity + ".apk")
        if (Files.isSymbolicLink(current.toPath()) || (current.exists() && !current.isFile))
            throw IOException("La copia temporal de Luna no es válida.")
        for (old in managed(dir)) {
            if ((old != current || !usable(old, now)) && !old.delete() && old.exists())
                throw IOException("No se pudo retirar una copia temporal anterior.")
        }
        return current
    }

    fun usable(file: File, now: Long): Boolean {
        if (!NAME.matches(file.name) || Files.isSymbolicLink(file.toPath()) || !file.isFile)
            return false
        val stamped = file.lastModified()
        return stamped > 0 && stamped <= now && now - stamped <= MAX_AGE_MS
    }

    fun promote(part: File, slot: File, now: Long) {
        Files.move(part.toPath(), slot.toPath(), StandardCopyOption.ATOMIC_MOVE)
        if (!slot.setLastModified(now)) {
            slot.delete()
            throw IOException("No se pudo limitar la duración de la copia temporal.")
        }
    }

    @Synchronized
    fun clean(cache: File, now: Long, installedCode: Long? = null) {
        val existing = File(cache, DIRECTORY)
        if (Files.isSymbolicLink(existing.toPath()) || !existing.isDirectory) return
        for (file in managed(existing)) {
            val same = NAME.matchEntire(file.name)?.groupValues?.get(1)?.toLongOrNull() == installedCode
            if (same || !usable(file, now)) file.delete()
        }
    }
}
