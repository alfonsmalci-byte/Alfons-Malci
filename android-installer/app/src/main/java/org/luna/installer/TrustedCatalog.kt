package org.luna.installer

import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.net.URI
import java.nio.ByteBuffer
import java.nio.charset.CodingErrorAction
import java.security.KeyFactory
import java.security.MessageDigest
import java.security.Signature
import java.security.interfaces.RSAPublicKey
import java.security.spec.X509EncodedKeySpec
import java.util.Base64
import javax.net.ssl.HttpsURLConnection

internal const val FILES_PACKAGE = "org.luna.files"
internal const val FILES_CERT = "caf2d3cdab23d77375f801dbd74cb72c30cab9f405a0ade42b4cc70562c52651"
internal const val CONTROL_PACKAGE = "org.luna.control"
internal const val CONTROL_CERT = "f39616e153527a65d445184ee28c129d8801147721b66cd054a32bb4558b9060"
internal const val INSTALLER_PACKAGE = "org.luna.installer"
internal const val INSTALLER_CERT = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"

internal data class CatalogEntry(
    val id: String,
    val title: String,
    val release: Release,
    val tag: String,
    val asset: String,
    val schema: Int = 1
)

/** Signed catalog data never determines its own trust roots, package allowlist or download host. */
internal object TrustedCatalog {
    private const val REPO = "https://github.com/alfonsmalci-byte/Alfons-Malci/releases/"
    private const val MAX_CATALOG = 32 * 1024
    private const val MAX_WINDOW = 31L * 86_400L
    internal const val QA_MAX_CORE_APK = 512L * 1024 * 1024
    private const val QA_CORE_MIN_VERSION = 6L

    // v4 is selected only by an explicitly opted-in, isolated bridge build.
    private fun maxCatalogBytes(entry: CatalogEntry): Long =
        if (entry.schema == 4 && entry.id == "luna" && entry.release.pkg == LUNA_PACKAGE &&
            entry.asset == APK_NAME && entry.release.code >= QA_CORE_MIN_VERSION) QA_MAX_CORE_APK else MAX_APK

    private val TAG = Regex("[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
    private val assetHosts = setOf("objects.githubusercontent.com", "release-assets.githubusercontent.com")
    private val fields = setOf("schema", "issuedAt", "expiresAt", "entries")
    private val rowFields = setOf(
        "id", "title", "packageName", "versionCode", "versionName", "apkSha256", "apkSize", "tag", "asset"
    )
    internal class CatalogIndexMissing : Exception()
    private data class Policy(val pkg: String, val cert: String, val asset: String)
    private val policies = mapOf(
        "installer" to Policy(INSTALLER_PACKAGE, INSTALLER_CERT, "LUNA-Installer.apk"),
        "luna" to Policy(LUNA_PACKAGE, LUNA_CERT, APK_NAME),
        "files" to Policy(FILES_PACKAGE, FILES_CERT, "LUNA-Files.apk"),
        "control" to Policy(CONTROL_PACKAGE, CONTROL_CERT, "LUNA-Control.apk")
    )

    fun fetch(): List<CatalogEntry> {
        val key = BuildConfig.MANIFEST_SPKI
        if (key.isBlank()) reject("No se ha configurado la clave pública del catálogo.")
        return selectFeed(BuildConfig.CATALOG_V4_BRIDGE) { fetchFeed(it, key) }
    }

    internal fun <T> selectFeed(bridge: Boolean, load: (Int) -> T): T {
        val max = if (bridge) 4 else 3
        for (schema in max downTo 1) {
            // A missing newer index is the only allowed fallback. If an index
            // exists, an invalid signature, missing signature or parse error
            // is surfaced instead of downgrading to a different publication.
            try { return load(schema) }
            catch (_: CatalogIndexMissing) { continue }
        }
        reject("No hay un catálogo oficial publicado.")
    }

    private fun fetchFeed(schema: Int, key: String): List<CatalogEntry> {
        val tag = "luna-catalog-v$schema"
        val index = "$tag.json"
        val signature = "$tag.sig"
        val payload = get(URI(REPO + "download/" + tag + "/" + index), true) {
            readSmall(it, MAX_CATALOG)
        }
        val sig = get(URI(REPO + "download/" + tag + "/" + signature)) {
            readSmall(it, MAX_SIGNATURE.toInt())
        }
        return parse(payload, sig, key, ReleaseFiles.now(), schema)
    }

    /** PackageManager certificate pin must hold even for an already-installed APK. */
    fun available(ctx: Context, entry: CatalogEntry): Boolean {
        val policy = policyFor(entry)
        val current = ReleaseFiles.installed(ctx, policy.pkg)
        if (current == null && policy.pkg == INSTALLER_PACKAGE)
            reject("No se pudo verificar el certificado de LUNA Installer instalado.")
        if (current != null && ReleaseFiles.cert(current) != policy.cert)
            reject("El certificado instalado no coincide. No se modificará la aplicación.")
        if (current != null && current.longVersionCode >= entry.release.code) return false
        if (entry.release.code < History(ctx).highestSuccessful(policy.pkg)) return false
        return true
    }

    /** Blocking I/O. The UI starts this only after a user action; the OS handles its own consent. */
    fun prepare(
        ctx: Context,
        entry: CatalogEntry,
        progress: (Long, Long) -> Unit = { _, _ -> }
    ): ReleaseFiles.Staged {
        val policy = policyFor(entry)
        if (!available(ctx, entry)) reject("Ya está instalada esa versión o una posterior.")
        val release = entry.release
        val trust = Trust(policy.pkg, BuildConfig.MANIFEST_SPKI, policy.cert)
        if (release.size > MAX_APK) return prepareLargeCore(ctx, entry, trust, progress)
        val file = File.createTempFile("luna-stage-", ".apk", ctx.cacheDir)
        try {
            val url = URI(REPO + "download/" + entry.tag + "/" + policy.asset)
            get(url) { input ->
                val digest = MessageDigest.getInstance("SHA-256")
                var copied = 0L
                val buffer = ByteArray(64 * 1024)
                progress(0, release.size)
                file.outputStream().use { out ->
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        if (count == 0) continue
                        copied += count
                        if (copied > release.size) reject("El APK supera el tamaño autenticado.")
                        digest.update(buffer, 0, count)
                        out.write(buffer, 0, count)
                        progress(copied, release.size)
                    }
                }
                val digestHex = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
                if (copied != release.size || digestHex != release.hash)
                    reject("El tamaño o la huella SHA-256 del APK no coincide.")
            }
            ReleaseFiles.verify(ctx, file, release, trust)
            return ReleaseFiles.Staged(file, release, trust, "Catálogo oficial")
        } catch (e: Exception) {
            file.delete()
            throw e
        }
    }


    private fun prepareLargeCore(
        ctx: Context, entry: CatalogEntry, trust: Trust, progress: (Long, Long) -> Unit
    ): ReleaseFiles.Staged {
        val release = entry.release
        val identityFields = listOf(entry.schema, entry.id, release.pkg, release.code, release.version,
            release.hash, release.size, entry.tag, entry.asset, trust.cert)
        val digest = MessageDigest.getInstance("SHA-256")
        val key = digest.digest(identityFields.joinToString("\u0000").toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it.toInt() and 255) }
        val file = CatalogRetry.slot(ctx.cacheDir, release.code, key, System.currentTimeMillis())
        val candidate = ReleaseFiles.Staged(file, release, trust, "Catálogo oficial", privateRetry = true)
        if (file.exists()) {
            ReleaseFiles.checkRetrySpace(ctx, release)
            progress(release.size, release.size)
            try {
                ReleaseFiles.recheck(ctx, candidate)
                return candidate
            } catch (e: Exception) {
                // A failed recheck needs a new, explicit download choice. Do not fetch silently.
                file.delete()
                throw e
            }
        }
        val url = URI(REPO + "download/" + entry.tag + "/" + entry.asset)
        val part = CatalogResume.copy(ctx.cacheDir, key, release.size, release.hash, maxCatalogBytes(entry),
            { offset -> CatalogBoundTransport(ctx, url, release.size).resume(offset) },
            freeSpace = { ctx.cacheDir.usableSpace }, progress = progress)
        try {
            CatalogRetry.promote(part, file, System.currentTimeMillis())
            ReleaseFiles.verify(ctx, file, release, trust)
            return candidate
        } catch (e: Exception) {
            file.delete()
            throw e
        }
    }

    /** Explicit offline fallback; its sole authorizer is the already-known APK signer. */
    @Suppress("DEPRECATION")
    fun importInstallerApk(ctx: Context, uri: Uri): ReleaseFiles.Staged {
        if (uri.scheme != "content") reject("Selecciona el APK en Archivos de Android.")
        val current = ReleaseFiles.installed(ctx, INSTALLER_PACKAGE)
            ?: reject("No se pudo comprobar el instalador existente.")
        if (ReleaseFiles.cert(current) != INSTALLER_CERT)
            reject("El certificado del instalador existente no coincide.")
        val file = File.createTempFile("luna-stage-", ".apk", ctx.cacheDir)
        try {
            val input = ctx.contentResolver.openInputStream(uri) ?: reject("No se pudo leer el archivo seleccionado.")
            val digest = MessageDigest.getInstance("SHA-256")
            var copied = 0L
            input.use { stream ->
                file.outputStream().use { out ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val count = stream.read(buffer)
                        if (count < 0) break
                        if (count == 0) continue
                        copied += count
                        if (copied > MAX_APK) reject("El APK supera el límite de tamaño permitido.")
                        digest.update(buffer, 0, count)
                        out.write(buffer, 0, count)
                    }
                }
            }
            val info = ctx.packageManager.getPackageArchiveInfo(
                file.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES
            ) ?: reject("Android no reconoce el APK o su firma.")
            val version = info.versionName.orEmpty()
            if (!VERSION.matches(version) || info.longVersionCode !in 1..Int.MAX_VALUE.toLong())
                reject("El APK no tiene una versión válida.")
            val release = Release(INSTALLER_PACKAGE, info.longVersionCode, version,
                digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }, copied, Long.MAX_VALUE)
            val trust = Trust(INSTALLER_PACKAGE, BuildConfig.MANIFEST_SPKI, INSTALLER_CERT)
            ReleaseFiles.verify(ctx, file, release, trust)
            return ReleaseFiles.Staged(file, release, trust, "APK local de Installer · sin manifiesto")
        } catch (e: Exception) {
            file.delete()
            throw e
        }
    }

    internal fun parse(payload: ByteArray, sig: ByteArray, publicSpki: String, now: Long, expectedSchema: Int = 1): List<CatalogEntry> {
        if (payload.size !in 1..MAX_CATALOG || sig.size.toLong() !in 1..MAX_SIGNATURE)
            reject("Catálogo o firma fuera de límite.")
        val authentic = runCatching {
            val key = KeyFactory.getInstance("RSA").generatePublic(
                X509EncodedKeySpec(Base64.getDecoder().decode(publicSpki))
            ) as RSAPublicKey
            require(key.modulus.bitLength() in 2048..8192)
            Signature.getInstance("SHA256withRSA").apply { initVerify(key); update(payload) }.verify(sig)
        }.getOrDefault(false)
        if (!authentic) reject("La firma del catálogo no es válida.")
        val root = try {
            val input = Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(payload)).toString()
            JSONObject(input)
        } catch (_: Exception) { reject("Formato del catálogo no válido.") }
        if (expectedSchema !in 1..4 || root.keys().asSequence().toSet() != fields ||
            root.number("schema") != expectedSchema.toLong())
            reject("Esquema de catálogo no reconocido.")
        val issued = root.number("issuedAt")
        val expires = root.number("expiresAt")
        if (issued !in (now - MAX_WINDOW)..(now + 300) ||
            expires <= now || expires <= issued || expires > issued + MAX_WINDOW)
            reject("El catálogo está caducado o tiene una fecha no válida.")
        val rows = root.optJSONArray("entries") ?: reject("Falta la lista de aplicaciones.")
        if (rows.length() > minOf(4, expectedSchema + 1)) reject("El catálogo contiene aplicaciones no autorizadas.")
        val seen = mutableSetOf<String>()
        val entries = List(rows.length()) { i ->
            val row = rows.optJSONObject(i) ?: reject("Entrada de catálogo no válida.")
            if (row.keys().asSequence().toSet() != rowFields) reject("Campos de entrada no reconocidos.")
            val id = row.string("id")
            if ((expectedSchema == 1 && id !in setOf("installer", "luna")) ||
                (expectedSchema == 2 && id !in setOf("installer", "luna", "files")))
                reject("La aplicación no pertenece a esta versión del catálogo.")
            val title = row.string("title")
            val pkg = row.string("packageName")
            val code = row.number("versionCode")
            val version = row.string("versionName")
            val hash = row.string("apkSha256")
            val size = row.number("apkSize")
            val tag = row.string("tag")
            val asset = row.string("asset")
            if (!seen.add(id) || title.length !in 1..60 || title != title.trim() ||
                title.any { it.isISOControl() || CharCategory.FORMAT == it.category || it == '\u2028' || it == '\u2029' })
                reject("Nombre o identificador duplicado en el catálogo.")
            val item = CatalogEntry(id, title, Release(pkg, code, version, hash, size, expires), tag, asset, expectedSchema)
            policyFor(item, now)
            item
        }
        if (expectedSchema == 4 && seen != policies.keys)
            reject("El catálogo v4 debe conservar todas las aplicaciones de Luna.")
        return entries
    }

    private fun policyFor(entry: CatalogEntry, now: Long = ReleaseFiles.now()): Policy {
        val p = policies[entry.id] ?: reject("La aplicación del catálogo no está autorizada.")
        val r = entry.release
        if (r.pkg != p.pkg || entry.asset != p.asset || !TAG.matches(entry.tag) ||
            r.code !in 1..Int.MAX_VALUE.toLong() || !VERSION.matches(r.version) ||
            !HEX.matches(r.hash) || r.size !in 1..maxCatalogBytes(entry) || r.expires <= now)
            reject("La entrada del catálogo no coincide con la política de seguridad.")
        return p
    }

    private fun JSONObject.number(k: String) = when (val value = opt(k)) {
        is Int -> value.toLong()
        is Long -> value
        else -> reject("El campo numérico del catálogo no es válido.")
    }

    private fun JSONObject.string(k: String): String =
        opt(k) as? String ?: reject("El campo de texto del catálogo no es válido.")

    private fun readSmall(input: InputStream, limit: Int): ByteArray {
        val out = ByteArrayOutputStream()
        val buffer = ByteArray(4096)
        var copied = 0
        while (true) {
            val count = input.read(buffer)
            if (count < 0) break
            copied += count
            if (copied > limit) reject("La respuesta del catálogo supera el límite permitido.")
            out.write(buffer, 0, count)
        }
        return out.toByteArray()
    }

    /** Only the fixed repository and the two GitHub object hosts may appear in redirects. */
    private fun <T> get(initial: URI, index: Boolean = false, consume: (InputStream) -> T): T {
        var url = initial
        var leftGithub = false
        repeat(5) {
            val host = url.host ?: reject("Origen de descarga no válido.")
            val allowed = when {
                host == "github.com" -> !leftGithub && url == initial
                host in assetHosts -> true
                else -> false
            }
            if (!allowed || url.scheme != "https" || url.rawUserInfo != null || url.rawFragment != null ||
                url.port != -1 || url.normalize() != url) reject("Redirección a un origen no autorizado.")
            if (host in assetHosts) leftGithub = true
            val conn = url.toURL().openConnection() as HttpsURLConnection
            try {
                conn.instanceFollowRedirects = false
                conn.connectTimeout = 12_000
                conn.readTimeout = 20_000
                conn.useCaches = false
                conn.setRequestProperty("Accept-Encoding", "identity")
                when (val code = conn.responseCode) {
                    301, 302, 303, 307, 308 -> {
                        val location = conn.getHeaderField("Location") ?: reject("Redirección incompleta.")
                        url = try { url.resolve(location) } catch (_: Exception) { reject("Redirección no válida.") }
                    }
                    200 -> return conn.inputStream.use(consume)
                    404 -> if (index) throw CatalogIndexMissing()
                        else reject("Falta un archivo de la publicación oficial.")
                    else -> reject("El servidor respondió con HTTP " + code + ".")
                }
            } finally { conn.disconnect() }
        }
        reject("Demasiadas redirecciones en la publicación.")
    }
}
