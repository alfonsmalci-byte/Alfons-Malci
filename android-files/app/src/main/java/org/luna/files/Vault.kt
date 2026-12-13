package org.luna.files

import android.content.Context
import android.util.AtomicFile
import org.json.JSONObject
import java.io.File
import java.io.InputStream
import java.util.UUID

internal data class Snapshot(val id: String, val name: String, val proof: Fingerprint, val created: Long, val kind: String)
internal class Vault(context: Context) {
    companion object {
        private val LOCK = Any()
        private const val COPY = "Copia interna"
        private const val COPY_FOR_TRASH = "Copia para papelera"
        private const val TRASH = "Papelera"
        private val ID = Regex("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
        private val SHA = Regex("[0-9a-f]{64}")
    }
    private val dir = File(context.noBackupFilesDir, "recovery_v1")
    private fun make() {
        if (!dir.isDirectory && !dir.mkdirs()) stop("No se pudo abrir el respaldo privado.")
    }
    private fun data(id: String): File {
        if (!ID.matches(id)) stop("Identificador de copia inválido.")
        return File(dir, id + ".bin")
    }
    private fun meta(id: String) = AtomicFile(File(dir, id + ".json"))
    fun used(): Long = (dir.listFiles() ?: emptyArray()).filter { it.name.endsWith(".bin") }
        .sumOf { it.length() }

    fun all(): List<Snapshot> = synchronized(LOCK) {
        (dir.listFiles() ?: emptyArray()).mapNotNull { item ->
            val id = item.name.removeSuffix(".json")
            if (!item.name.endsWith(".json") || !ID.matches(id) || item.length() > 4096) null
            else runCatching { read(id) }.getOrNull()
        }.sortedByDescending { it.created }
    }
    private fun read(id: String): Snapshot {
        val raw = meta(id).readFully()
        if (raw.size > 4096) stop("Metadatos de copia fuera de límite.")
        val json = JSONObject(raw.toString(Charsets.UTF_8))
        val name = safeName(json.getString("name"))
        val bytes = json.getLong("size")
        val hash = json.getString("sha")
        val kind = json.getString("kind")
        if (bytes !in 0..MAX_SNAPSHOT || !SHA.matches(hash) || kind !in setOf(COPY, COPY_FOR_TRASH, TRASH))
            stop("El registro de copia no es válido.")
        return Snapshot(id, name, Fingerprint(bytes, hash), json.getLong("created"), kind)
    }
    private fun write(snapshot: Snapshot) {
        val output = meta(snapshot.id)
        val stream = output.startWrite()
        try {
            val json = JSONObject().put("name", snapshot.name).put("size", snapshot.proof.bytes)
                .put("sha", snapshot.proof.sha).put("created", snapshot.created).put("kind", snapshot.kind)
            stream.write(json.toString().encodeToByteArray())
            output.finishWrite(stream)
        } catch (e: Exception) {
            output.failWrite(stream)
            throw e
        }
    }

    fun save(storage: Storage, doc: Doc, trash: Boolean, progress: (Long) -> Unit = {}): Snapshot = synchronized(LOCK) {
        make()
        if (doc.folder || doc.virtual || doc.size?.let { it > MAX_SNAPSHOT } == true)
            stop("La copia interna admite archivos completos de hasta 64 MiB.")
        if (all().size >= 256) stop("Hay 256 copias guardadas. No se retiró ningún archivo.")
        val room = (MAX_VAULT - used()).coerceAtMost(MAX_SNAPSHOT)
        if (room <= 0L) stop("La caja de copias alcanzó su límite de 192 MiB.")
        val name = safeName(doc.name)
        val id = UUID.randomUUID().toString()
        val out = data(id)
        try {
            val fp = storage.snapshotSource(doc).use { input ->
                out.outputStream().use { file ->
                    fingerprint(input, room, file, progress).also { file.fd.sync() }
                }
            }
            val snap = Snapshot(id, name, fp, System.currentTimeMillis(), if (trash) COPY_FOR_TRASH else COPY)
            if (!verify(snap) || !storage.verify(doc, fp)) stop("La huella de la copia interna no coincide con el original.")
            write(snap)
            snap
        } catch (e: Exception) {
            // This uncommitted file was created by this operation; never remove an existing backup or original.
            out.delete()
            throw e
        }
    }
    fun markTrash(snapshot: Snapshot) = synchronized(LOCK) {
        if (snapshot.kind != COPY_FOR_TRASH || !verify(snapshot)) stop("La copia de recuperación no se pudo comprobar.")
        write(snapshot.copy(kind = TRASH))
    }
    fun open(snapshot: Snapshot): InputStream = data(snapshot.id).inputStream()
    fun verify(snapshot: Snapshot): Boolean =
        runCatching { open(snapshot).use { fingerprint(it, snapshot.proof.bytes) } == snapshot.proof }.getOrDefault(false)
}
