package org.luna.control
import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import java.io.ByteArrayOutputStream
import java.net.URI
import javax.net.ssl.HttpsURLConnection

internal object PublicSource {
    private const val BASE = "https://api.github.com/repos/alfonsmalci-byte/Alfons-Malci/"
    private const val MAX_BYTES = 2 * 1024 * 1024
    private val paths = mapOf(ISSUE to "issues/3", COMMENTS to "issues/3/comments?per_page=30",
        RUNS to "actions/runs?per_page=25", RELEASES to "releases?per_page=20")
    fun fetch(source: String): Evidence {
        val path = paths[source] ?: throw SourceProblem("Origen no permitido.")
        val first = download(path)
        val body = if (source == COMMENTS && first.page != null) download(path + "&page=" + first.page).body else first.body
        return when (source) {
            ISSUE -> GitData.issue(body)
            COMMENTS -> GitData.comments(body)
            RUNS -> GitData.runs(body)
            RELEASES -> GitData.releases(body)
            else -> throw SourceProblem("Origen no permitido.")
        }
    }
    private data class Response(val body: String, val page: Int?)
    private fun download(path: String): Response {
        val request = URI(BASE + path).toURL().openConnection() as HttpsURLConnection
        return try {
            request.instanceFollowRedirects = false
            request.connectTimeout = 12_000
            request.readTimeout = 12_000
            request.useCaches = false
            request.requestMethod = "GET"
            request.setRequestProperty("Accept", "application/vnd.github+json")
            request.setRequestProperty("X-GitHub-Api-Version", "2022-11-28")
            request.setRequestProperty("User-Agent", "LUNA-Control/1.0")
            request.setRequestProperty("Accept-Encoding", "identity")
            val code = request.responseCode
            if (code == 429 || (code == 403 && request.getHeaderField("X-RateLimit-Remaining") == "0"))
                throw SourceProblem("GitHub alcanzó el límite de consultas; conserva la última evidencia.")
            if (code != 200) throw SourceProblem("GitHub respondió HTTP $code; conserva la última evidencia.")
            val last = request.getHeaderField("Link").orEmpty().split(',')
                .firstOrNull { it.contains("rel=\"last\"") }
            val page = Regex("[?&]page=(\\d+)").find(last.orEmpty())?.groupValues?.get(1)?.toIntOrNull()
                ?.takeIf { it in 2..1000 }
            val body = request.inputStream.use { input ->
                val out = ByteArrayOutputStream()
                val block = ByteArray(16 * 1024)
                val limit = android.os.SystemClock.elapsedRealtime() + 30_000L
                var read = 0
                while (true) {
                    if (android.os.SystemClock.elapsedRealtime() > limit)
                        throw SourceProblem("La consulta tardó demasiado; conserva la última evidencia.")
                    val count = input.read(block)
                    if (count < 0) break
                    read += count
                    if (read > MAX_BYTES) throw SourceProblem("La respuesta superó el límite de lectura.")
                    out.write(block, 0, count)
                }
                out.toString("UTF-8")
            }
            Response(body, page)
        } finally { request.disconnect() }
    }
}

internal data class AppState(val name: String, val status: String)
@Suppress("DEPRECATION")
internal fun appStates(ctx: Context): List<AppState> =
    listOf("LUNA Installer" to INSTALLER, "Luna Autónoma" to "org.luna.autonoma", "LUNA Files" to "org.luna.files",
        "LUNA Control" to "org.luna.control").map { (name, pkg) ->
        val info = try { ctx.packageManager.getPackageInfo(pkg, 0) }
            catch (_: PackageManager.NameNotFoundException) { null }
        AppState(name, info?.let { "Instalada: " + it.versionName.orEmpty() + " (" + it.longVersionCode + ")" } ?: "No instalada")
    }

internal object InstallerSource {
    @Suppress("DEPRECATION")
    fun read(ctx: Context): Evidence {
        val pm = ctx.packageManager
        val provider = pm.resolveContentProvider(AUTHORITY, 0)
            ?: throw SourceProblem("Proveedor de Installer no disponible.")
        if (provider.packageName != INSTALLER)
            throw SourceProblem("El proveedor no pertenece a Installer autorizado.")
        val pkg = try { pm.getPackageInfo(INSTALLER, PackageManager.GET_SIGNING_CERTIFICATES) }
            catch (_: PackageManager.NameNotFoundException) { throw SourceProblem("Installer no está disponible.") }
        val info = pkg.signingInfo
        val signer = info?.apkContentsSigners?.singleOrNull()
        if (info == null || info.hasMultipleSigners() || signer == null || sha(signer.toByteArray()) != INSTALLER_PIN)
            throw SourceProblem("El certificado de Installer no coincide. Historial bloqueado.")
        val cursor = try { ctx.contentResolver.query(Uri.parse("content://$AUTHORITY/events"), null, null, null, null) }
            catch (_: SecurityException) { throw SourceProblem("Installer no autorizó el certificado de Control.") }
            ?: throw SourceProblem("Installer no devolvió un historial legible.")
        val rows = cursor.use { c ->
            val expected = arrayOf("id", "occurred_at", "kind", "title", "detail")
            if (!c.columnNames.contentEquals(expected) || c.count > 200)
                throw SourceProblem("El formato del historial de Installer no coincide.")
            val idSeen = HashSet<Long>()
            buildList {
                while (c.moveToNext()) {
                    if ((0..4).any { c.isNull(it) } || c.getType(0) != android.database.Cursor.FIELD_TYPE_INTEGER ||
                        c.getType(1) != android.database.Cursor.FIELD_TYPE_INTEGER)
                        throw SourceProblem("Installer devolvió un evento incompleto.")
                    val id = c.getLong(0)
                    val at = c.getLong(1)
                    if (id <= 0 || !idSeen.add(id) || at <= 0)
                        throw SourceProblem("Installer devolvió un evento inválido.")
                    val kind = c.getString(2)
                    if (kind !in setOf("installation", "update", "notification", "download", "catalog", "pending", "error", "event"))
                        throw SourceProblem("Installer devolvió un tipo desconocido.")
                    add(Event("installer-$id", HISTORY, at, kind, clean(c.getString(3), 140), clean(c.getString(4), 220)))
                }
            }
        }
        return Evidence(rows)
    }
}
