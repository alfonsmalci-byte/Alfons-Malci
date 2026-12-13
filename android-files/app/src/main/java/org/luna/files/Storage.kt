package org.luna.files

import android.content.ContentResolver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.DocumentsContract
import android.provider.DocumentsContract.Document
import java.io.File
import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.UUID

internal data class Doc(val tree: Uri, val uri: Uri, val id: String, val name: String,
                        val mime: String, val size: Long?, val modified: Long?, val flags: Int) {
    val folder get() = mime == FOLDER
    val kind get() = category(name, mime)
    val virtual get() = flags and (Document.FLAG_VIRTUAL_DOCUMENT or Document.FLAG_PARTIAL) != 0
    fun supports(flag: Int) = flags and flag != 0
    val identity get() = uri.authority.orEmpty() + ":" + id
}
internal data class DocList(val docs: List<Doc>, val limited: Boolean)
internal data class Match(val doc: Doc, val folder: String, val parent: Doc)
internal data class Search(val docs: List<Match>, val visited: Int, val partial: Boolean)
internal data class DuplicateReport(val groups: List<List<Match>>, val read: Int, val skipped: Int, val partial: Boolean)
internal data class Copy(val doc: Doc, val proof: Fingerprint, val source: Doc)
internal data class Removal(val source: Doc, val from: Doc, val copy: Copy? = null, val recovery: Snapshot? = null)

internal class Storage(context: Context) {
    private val app = context.applicationContext
    private val resolver: ContentResolver = app.contentResolver
    private val fields = arrayOf(Document.COLUMN_DOCUMENT_ID, Document.COLUMN_DISPLAY_NAME, Document.COLUMN_MIME_TYPE,
        Document.COLUMN_SIZE, Document.COLUMN_LAST_MODIFIED, Document.COLUMN_FLAGS)
    private val prefs = app.getSharedPreferences("selected_folders", Context.MODE_PRIVATE)

    fun grant(uri: Uri, flags: Int): Doc {
        if (uri.scheme != "content" || !DocumentsContract.isTreeUri(uri)) stop("Selecciona una carpeta válida en Archivos de Android.")
        val granted = flags and (Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
        if (granted and Intent.FLAG_GRANT_READ_URI_PERMISSION == 0) stop("Android no concedió acceso de lectura.")
        resolver.takePersistableUriPermission(uri, granted)
        return root(uri)
    }

    fun roots(): List<Uri> = resolver.persistedUriPermissions.filter { it.isReadPermission && DocumentsContract.isTreeUri(it.uri) }
        .map { it.uri }
    fun saved(): Uri? = prefs.getString("current_tree", null)?.let(Uri::parse)?.takeIf { it in roots() }
    fun persistRoot(uri: Uri) { prefs.edit().putString("current_tree", uri.toString()).apply() }
    private fun granted(tree: Uri, write: Boolean = false) = resolver.persistedUriPermissions.any {
        it.uri == tree && it.isReadPermission && (!write || it.isWritePermission)
    }
    private fun requireGrant(tree: Uri, write: Boolean = false) {
        if (!granted(tree, write)) stop(if (write) "Android solo concedió lectura para esta carpeta." else "Android ya no concede acceso a esta carpeta.")
    }
    fun root(tree: Uri): Doc {
        requireGrant(tree)
        val uri = DocumentsContract.buildDocumentUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree))
        return stat(tree, uri).also { if (!it.folder) stop("El permiso no corresponde a una carpeta.") }
    }
    fun stat(tree: Uri, uri: Uri): Doc {
        requireGrant(tree)
        return resolver.query(uri, fields, null, null, null)?.use { c ->
            if (!c.moveToFirst()) null else read(tree, c)
        } ?: stop("No se pudo consultar el elemento.")
    }
    private fun read(tree: Uri, c: android.database.Cursor): Doc {
        val id = c.getString(0) ?: stop("El proveedor no identifica el documento.")
        val name = c.getString(1)?.takeIf { it.isNotBlank() } ?: "(sin nombre)"
        val size = if (c.isNull(3)) null else c.getLong(3).takeIf { it >= 0 }
        val modified = if (c.isNull(4)) null else c.getLong(4).takeIf { it > 0 }
        return Doc(tree, DocumentsContract.buildDocumentUriUsingTree(tree, id), id, name, c.getString(2) ?: RAW,
            size, modified, c.getInt(5))
    }
    fun children(folder: Doc, limit: Int = 500): DocList {
        requireGrant(folder.tree)
        if (!folder.folder) stop("No es una carpeta.")
        val path = DocumentsContract.buildChildDocumentsUriUsingTree(folder.tree, folder.id)
        return resolver.query(path, fields, null, null, null)?.use { c ->
            val rows = ArrayList<Doc>()
            while (rows.size < limit && c.moveToNext()) rows.add(read(folder.tree, c))
            DocList(rows.sortedWith(compareBy<Doc> { !it.folder }.thenBy { fold(it.name) }), c.moveToNext())
        } ?: stop("El proveedor no permitió enumerar la carpeta.")
    }
    private fun checkedInput(doc: Doc): InputStream {
        requireGrant(doc.tree)
        if (doc.folder || doc.virtual) stop("El proveedor no ofrece un archivo completo que se pueda leer.")
        return resolver.openInputStream(doc.uri) ?: stop("No se pudo abrir el archivo.")
    }
    fun scan(start: Doc, query: String = ""): Search {
        val pending = ArrayDeque<Triple<Doc, Int, String>>()
        pending.add(Triple(start, 0, start.name))
        val visited = hashSetOf(start.identity)
        val found = arrayListOf<Match>()
        var count = 0
        var limited = false
        while (pending.isNotEmpty() && count < MAX_SCAN) {
            val (dir, depth, label) = pending.removeFirst()
            val list = try { children(dir, MAX_SCAN - count) } catch (e: Exception) {
                if (depth == 0) throw e
                limited = true
                continue
            }
            limited = limited || list.limited
            for (file in list.docs) {
                count++
                if (!visited.add(file.identity)) continue
                if (file.folder) {
                    if (depth < MAX_DEPTH) pending.add(Triple(file, depth + 1, label + "/" + file.name))
                    else limited = true
                } else if (fold(file.name).contains(fold(query))) found.add(Match(file, label, dir))
            }
        }
        return Search(found, count, limited || pending.isNotEmpty())
    }
    fun duplicates(root: Doc): DuplicateReport {
        val scan = scan(root)
        val byIdentity = HashMap<String, Match>()
        val digests = ArrayList<Pair<String, Fingerprint>>()
        var budget = MAX_DUPLICATE_TOTAL
        var skipped = 0
        for (row in scan.docs) {
            val d = row.doc
            val n = d.size
            if (n == null || n > MAX_DUPLICATE_FILE || n > budget || d.virtual) { skipped++; continue }
            // Debit the full advertised size before reading; changed or untrusted sizes never exceed the global cap.
            budget -= n
            try {
                val hash = checkedInput(d).use { fingerprint(it, n) }
                if (hash.bytes != n) { skipped++; continue }
                byIdentity[d.identity] = row
                digests.add(d.identity to hash)
            } catch (_: Exception) { skipped++ }
        }
        return DuplicateReport(groupDuplicates(digests).map { it.map { id -> byIdentity.getValue(id) } }, digests.size, skipped, scan.partial)
    }
    fun verify(doc: Doc, expect: Fingerprint): Boolean =
        checkedInput(doc).use { fingerprint(it, expect.bytes) } == expect

    private fun unique(dir: Doc, name: String, except: String? = null) {
        val current = children(dir, 2000)
        if (current.limited) stop("Hay demasiados elementos para descartar sobrescrituras en esta carpeta.")
        if (current.docs.any { it.identity != except && fold(it.name) == fold(name) })
            stop("Ya existe un elemento con ese nombre. No se sobrescribió.")
    }

    fun parentContains(dir: Doc, doc: Doc): Boolean = children(dir, 2000).let {
        !it.limited && it.docs.any { row -> row.identity == doc.identity && row.name == doc.name }
    }

    fun rename(doc: Doc, parent: Doc, raw: String): Doc {
        requireGrant(doc.tree, true)
        val name = safeName(raw)
        if (!doc.supports(Document.FLAG_SUPPORTS_RENAME) || doc.virtual || !parentContains(parent, doc))
            stop("El proveedor no permite renombrar este elemento de forma segura.")
        if (name == doc.name) return doc
        unique(parent, name, except = doc.identity)
        val uri = DocumentsContract.renameDocument(resolver, doc.uri, name)
            ?: stop("El proveedor rechazó el nombre. Revisa la carpeta.")
        val updated = stat(doc.tree, DocumentsContract.buildDocumentUriUsingTree(doc.tree, DocumentsContract.getDocumentId(uri)))
        if (updated.name != name || !parentContains(parent, updated))
            stop("El proveedor devolvió un nombre diferente. Revisa la carpeta antes de continuar.")
        return updated
    }

    private fun writeVerified(dir: Doc, raw: String, source: () -> InputStream,
                              expect: Fingerprint?, progress: (Long) -> Unit): Pair<Doc, Fingerprint> {
        requireGrant(dir.tree, true)
        if (!dir.supports(Document.FLAG_DIR_SUPPORTS_CREATE)) stop("El proveedor no permite crear archivos en esa carpeta.")
        val name = safeName(raw)
        unique(dir, name)
        val tempName = "LUNA-verificacion-" + UUID.randomUUID().toString() + ".tmp"
        unique(dir, tempName)
        val uri = DocumentsContract.createDocument(resolver, dir.uri, RAW, tempName)
            ?: stop("El proveedor rechazó crear la copia temporal.")
        val temp = stat(dir.tree, DocumentsContract.buildDocumentUriUsingTree(dir.tree, DocumentsContract.getDocumentId(uri)))
        if (temp.name != tempName || temp.folder || !parentContains(dir, temp)) stop("El proveedor no creó un archivo temporal identificable. No se escribió contenido.")
        try {
            val result = source().use { input ->
                (resolver.openOutputStream(temp.uri, "w") ?: stop("No se pudo escribir la copia temporal.")).use {
                    fingerprint(input, expect?.bytes ?: MAX_COPY, it, progress)
                }
            }
            if ((expect != null && result != expect) || !verify(temp, result)) stop("La copia no coincide con el original.")
            if (!temp.supports(Document.FLAG_SUPPORTS_RENAME)) stop("El proveedor no puede finalizar la copia con el nombre original.")
            val final = rename(temp, dir, name)
            if (!verify(final, result)) stop("No se pudo verificar el archivo con su nombre final.")
            return final to result
        } catch (e: Exception) {
            val detail = (e as? FileProblem)?.message ?: "La escritura o la verificación no pudo completarse."
            stop(detail + " No se eliminó el origen; revisa la carpeta si quedó una copia temporal.")
        }
    }

    fun copy(doc: Doc, dir: Doc, progress: (Long) -> Unit = {}): Copy {
        if (doc.folder || doc.virtual || doc.size?.let { it > MAX_COPY } == true)
            stop("Solo se pueden copiar archivos completos de hasta 128 MiB.")
        val (result, proof) = writeVerified(dir, doc.name, { checkedInput(doc) }, null, progress)
        if (!verify(doc, proof)) stop("El original cambió durante la copia. No se eliminó.")
        return Copy(result, proof, doc)
    }

    fun snapshotSource(doc: Doc): InputStream = checkedInput(doc)

    fun restore(snapshot: Snapshot, dir: Doc, vault: Vault, progress: (Long) -> Unit = {}): Doc =
        writeVerified(dir, snapshot.name, { vault.open(snapshot) }, snapshot.proof, progress).first

    /** Callback is only reached after the separate, explicit UI confirmation. */
    fun removeConfirmed(request: Removal, vault: Vault) {
        val source = request.source
        val from = request.from
        requireGrant(source.tree, true)
        if (source.folder || source.virtual || !parentContains(from, source))
            stop("El origen cambió o no es un archivo completo.")
        val proof = request.copy?.proof ?: request.recovery?.proof ?: stop("No existe una copia verificada.")
        if (request.copy != null && (request.copy.doc.identity == source.identity || !verify(request.copy.doc, proof)))
            stop("No se pudo volver a verificar la copia de destino. El original sigue en su carpeta.")
        if (request.recovery != null && !vault.verify(request.recovery))
            stop("No se pudo volver a verificar la copia de recuperación. El original sigue en su carpeta.")
        if (!verify(source, proof)) stop("El original cambió. No se retiró.")
        val allowed = if (source.supports(Document.FLAG_SUPPORTS_REMOVE)) {
            DocumentsContract.removeDocument(resolver, source.uri, from.uri)
        } else if (source.supports(Document.FLAG_SUPPORTS_DELETE)) {
            DocumentsContract.deleteDocument(resolver, source.uri)
        } else false
        if (!allowed) stop("El proveedor no permite retirar el original. La copia sigue disponible.")
        val actual = runCatching { children(from, 2000) }.getOrNull()
        if (actual == null || actual.limited || actual.docs.any { it.identity == source.identity })
            stop("El proveedor no permite confirmar la retirada del original. La copia sigue disponible.")
    }

    @Suppress("DEPRECATION")
    fun inspect(doc: Doc): List<String> {
        if (doc.folder || doc.virtual) stop("No se puede inspeccionar este elemento.")
        val basic = listOf("Tipo: " + doc.mime, "Tamaño: " + (doc.size?.let { it.toString() + " bytes" } ?: "no indicado"))
        return basic + when (doc.kind) {
            Category.APK -> {
                if (doc.size?.let { it > MAX_COPY } == true) stop("El APK supera el límite para inspección.")
                val file = File.createTempFile("luna-inspect-", ".apk", app.cacheDir)
                try {
                    checkedInput(doc).use { input -> file.outputStream().use { fingerprint(input, MAX_COPY, it) } }
                    val info = app.packageManager.getPackageArchiveInfo(file.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES)
                        ?: stop("Android no pudo analizar el APK o su firma.")
                    val certs = info.signingInfo?.apkContentsSigners.orEmpty().map {
                        hex(MessageDigest.getInstance("SHA-256").digest(it.toByteArray()))
                    }
                    listOf("Paquete: " + info.packageName, "Versión: " + info.versionName.orEmpty() + " (" + info.longVersionCode + ")",
                        "Android mínimo (API): " + (info.applicationInfo?.minSdkVersion ?: "sin dato"),
                        if (certs.isEmpty()) "Android no informó de un certificado."
                        else "Certificados SHA-256:\n" + certs.joinToString("\n"),
                        "Inspección local; no confirma que proceda de una publicación oficial.")
                } finally { file.delete() }
            }
            Category.MODEL -> {
                val format = extension(doc.name)
                val header = checkedInput(doc).use { input ->
                    val bytes = ByteArray(24)
                    var got = 0
                    while (got < bytes.size) {
                        val n = input.read(bytes, got, bytes.size - got)
                        if (n <= 0) break
                        got += n
                    }
                    bytes.copyOf(got)
                }
                if (format == "gguf" && header.size >= 24 && String(header, 0, 4, Charsets.US_ASCII) == "GGUF") {
                    val fields = ByteBuffer.wrap(header).order(ByteOrder.LITTLE_ENDIAN)
                    val version = fields.getInt(4)
                    val tensors = fields.getLong(8)
                    if (version in 2..3 && tensors >= 0) listOf("Cabecera GGUF v" + version, "Tensores declarados: " + tensors,
                        "Solo cabecera; no prueba que el modelo se pueda cargar.")
                    else listOf("Cabecera GGUF reconocida; versión o contador no interpretados.")
                } else listOf("Extensión: " + format, "No se validó la compatibilidad ni se ejecutó el modelo.")
            }
            else -> listOf("Solo se leyó la información del proveedor.")
        }
    }
}
