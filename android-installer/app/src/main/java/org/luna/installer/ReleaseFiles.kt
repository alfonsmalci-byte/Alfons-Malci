package org.luna.installer

import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.net.Uri
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.net.URI
import java.security.MessageDigest
import java.util.zip.ZipFile
import javax.net.ssl.HttpsURLConnection

internal object ReleaseFiles {
    val production = Trust(LUNA_PACKAGE, BuildConfig.MANIFEST_SPKI, LUNA_CERT)
    val localBundle: Trust get() = if (BuildConfig.DEBUG && BuildConfig.QA_SPKI.isNotBlank() && HEX.matches(BuildConfig.QA_CERT))
        Trust(QA_PACKAGE, BuildConfig.QA_SPKI, BuildConfig.QA_CERT) else production
    data class Staged(val apk: File, val release: Release, val trust: Trust, val source: String,
                      val privateRetry: Boolean = false) {
        fun delete() { if (!privateRetry) apk.delete() }
    }

    private const val BASE = "https://github.com/alfonsmalci-byte/Alfons-Malci/releases/latest/download/"
    private val redirectAsset = setOf("objects.githubusercontent.com", "release-assets.githubusercontent.com")

    private fun transfer(stream: InputStream, output: OutputStream, limit: Long): Pair<Long, String> {
        val digest = MessageDigest.getInstance("SHA-256")
        val bytes = ByteArray(32 * 1024)
        var size = 0L
        while (true) {
            val count = stream.read(bytes)
            if (count < 0) break
            if (count == 0) continue
            size += count
            if (size > limit) reject("El archivo supera el límite de tamaño permitido.")
            digest.update(bytes, 0, count)
            output.write(bytes, 0, count)
        }
        return size to digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }
    private fun bytes(input: InputStream, limit: Long): ByteArray = input.use {
        val out = ByteArrayOutputStream()
        transfer(it, out, limit)
        out.toByteArray()
    }
    private fun download(asset: String, reader: (InputStream) -> Unit) {
        require(asset in setOf(MANIFEST_NAME, SIGNATURE_NAME, APK_NAME))
        var url = URI(BASE + asset)
        repeat(5) {
            val host = url.host ?: reject("Origen de descarga no válido.")
            val goodPath = host == "github.com" &&
                url.path.startsWith("/alfonsmalci-byte/Alfons-Malci/releases/download/") &&
                url.path.endsWith("/" + asset) && url.normalize() == url
            if (url.scheme != "https" || url.userInfo != null || url.fragment != null || url.port != -1 ||
                !(url == URI(BASE + asset) || goodPath || host in redirectAsset)) reject("Redirección a un origen no autorizado.")
            val connection = url.toURL().openConnection() as HttpsURLConnection
            try {
                connection.instanceFollowRedirects = false
                connection.connectTimeout = 12_000
                connection.readTimeout = 20_000
                connection.useCaches = false
                connection.setRequestProperty("Accept-Encoding", "identity")
                val code = connection.responseCode
                if (code in setOf(301, 302, 303, 307, 308)) {
                    val location = connection.getHeaderField("Location") ?: reject("Redirección incompleta.")
                    url = url.resolve(location)
                } else {
                    if (code == 404) reject("No hay una publicación oficial disponible.")
                    if (code != 200) reject("El servidor respondió con HTTP " + code + ".")
                    connection.inputStream.use(reader)
                    return
                }
            } finally { connection.disconnect() }
        }
        reject("Demasiadas redirecciones en la publicación.")
    }

    fun remoteManifest(): Release {
        if (production.key.isEmpty()) reject("El canal oficial no tiene clave pública de publicaciones configurada.")
        var manifest = ByteArray(0)
        var sig = ByteArray(0)
        download(MANIFEST_NAME) { manifest = bytes(it, MAX_MANIFEST) }
        download(SIGNATURE_NAME) { sig = bytes(it, MAX_SIGNATURE) }
        return ManifestVerifier.read(manifest, sig, production, now())
    }

    fun remoteApk(ctx: Context, release: Release): Staged {
        if (release.pkg != production.pkg || release.expires <= now()) reject("Consulta de nuevo la publicación.")
        val apk = scratch(ctx, ".apk")
        try {
            download(APK_NAME) { stream -> copyVerified(stream, apk, release) }
            verify(ctx, apk, release, production)
            return Staged(apk, release, production, "Publicación oficial")
        } catch (e: Exception) { apk.delete(); throw e }
    }

    fun importBundle(ctx: Context, uri: Uri): Staged {
        if (uri.scheme != "content") reject("Selecciona el archivo en Archivos de Android.")
        val trust = localBundle
        val archive = scratch(ctx, ".zip")
        val apk = scratch(ctx, ".apk")
        try {
            val input = ctx.contentResolver.openInputStream(uri) ?: reject("No se pudo leer el archivo seleccionado.")
            input.use { stream -> archive.outputStream().use { transfer(stream, it, MAX_BUNDLE) } }
            val release = ZipFile(archive).use { zip ->
                val manifest = zip.getEntry(MANIFEST_NAME) ?: reject("Falta el manifiesto autenticado.")
                val sig = zip.getEntry(SIGNATURE_NAME) ?: reject("Falta la firma del manifiesto.")
                val entry = zip.getEntry(APK_NAME) ?: reject("Falta Luna.apk.")
                if (zip.size() != 3 || listOf(manifest, sig, entry).any { it.isDirectory })
                    reject("El ZIP debe contener exactamente el manifiesto, su firma y Luna.apk.")
                val info = ManifestVerifier.read(bytes(zip.getInputStream(manifest), MAX_MANIFEST),
                    bytes(zip.getInputStream(sig), MAX_SIGNATURE), trust, now())
                if (entry.size != info.size) reject("El tamaño del APK no coincide con el manifiesto.")
                zip.getInputStream(entry).use { copyVerified(it, apk, info) }
                info
            }
            verify(ctx, apk, release, trust)
            return Staged(apk, release, trust, "Archivo con manifiesto")
        } catch (e: Exception) { apk.delete(); throw e } finally { archive.delete() }
    }

    fun importApk(ctx: Context, uri: Uri): Staged {
        if (uri.scheme != "content") reject("Selecciona el archivo en Archivos de Android.")
        val apk = scratch(ctx, ".apk")
        try {
            val input = ctx.contentResolver.openInputStream(uri) ?: reject("No se pudo leer el archivo seleccionado.")
            val (length, checksum) = input.use { stream -> apk.outputStream().use { transfer(stream, it, MAX_APK) } }
            val info = archive(ctx, apk)
            val version = info.versionName.orEmpty()
            if (!VERSION.matches(version)) reject("El APK no tiene una versión válida.")
            val release = Release(production.pkg, info.longVersionCode, version, checksum, length, Long.MAX_VALUE)
            verify(ctx, apk, release, production)
            return Staged(apk, release, production, "APK local · sin manifiesto")
        } catch (e: Exception) { apk.delete(); throw e }
    }

    private fun copyVerified(input: InputStream, apk: File, release: Release) {
        val (size, checksum) = apk.outputStream().use { transfer(input, it, release.size) }
        if (size != release.size || checksum != release.hash) reject("La huella SHA-256 del APK no coincide.")
    }
    private fun scratch(ctx: Context, suffix: String) = File.createTempFile("luna-stage-", suffix, ctx.cacheDir)
    fun cleanStale(ctx: Context) {
        val older = System.currentTimeMillis() - 86400_000L
        ctx.cacheDir.listFiles()?.filter { it.name.startsWith("luna-stage-") && it.lastModified() < older }
            ?.forEach { it.delete() }
    }
    @Suppress("DEPRECATION")
    private fun archive(ctx: Context, file: File): PackageInfo =
        ctx.packageManager.getPackageArchiveInfo(file.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES)
            ?: reject("Android no reconoce el APK o su firma.")
    @Suppress("DEPRECATION")
    fun installed(ctx: Context, pkg: String): PackageInfo? = try {
        ctx.packageManager.getPackageInfo(pkg, PackageManager.GET_SIGNING_CERTIFICATES)
    } catch (_: PackageManager.NameNotFoundException) { null }
    fun cert(info: PackageInfo): String? {
        val signing = info.signingInfo ?: return null
        if (signing.hasMultipleSigners()) return null
        return signing.apkContentsSigners?.singleOrNull()?.toByteArray()?.let(::hash)
    }
    fun verify(ctx: Context, file: File, release: Release, trust: Trust) {
        if (release.expires <= now() || release.pkg != trust.pkg || release.code < 1L) reject("Publicación no válida.")
        val info = archive(ctx, file)
        if (info.packageName != trust.pkg || info.longVersionCode != release.code ||
            info.versionName != release.version || cert(info) != trust.cert) reject("El identificador, versión o certificado del APK no coincide.")
        if (info.applicationInfo?.minSdkVersion?.let { it > android.os.Build.VERSION.SDK_INT } != false)
            reject("Esta versión requiere un Android más reciente.")
        checkVersion(ctx, release, trust)
    }
    fun checkVersion(ctx: Context, release: Release, trust: Trust) {
        val current = installed(ctx, release.pkg)
        if (current != null) {
            if (cert(current) != trust.cert) reject("La firma instalada no coincide. No se desinstalará la app.")
            if (release.code <= current.longVersionCode) reject("Ya está instalada esa versión o una posterior.")
        }
        if (release.code < History(ctx).highestSuccessful(release.pkg)) reject("No se permiten versiones anteriores.")
    }
    fun checkRetrySpace(ctx: Context, release: Release) {
        if (ctx.cacheDir.usableSpace < CatalogResume.requiredFreeBytes(release.size, release.size))
            reject("No hay espacio libre suficiente para instalar la copia temporal de Luna.")
    }
    fun recheck(ctx: Context, stage: Staged) {
        if (stage.privateRetry) {
            if (!CatalogRetry.usable(stage.apk, System.currentTimeMillis()))
                reject("La copia temporal de Luna ya no está disponible. Vuelve a elegirla en el catálogo.")
            checkRetrySpace(ctx, stage.release)
        }
        if (!stage.apk.isFile) reject("El archivo temporal ya no está disponible.")
        val actual = stage.apk.inputStream().use { transfer(it, object : OutputStream() {
            override fun write(b: Int) = Unit
            override fun write(b: ByteArray, off: Int, len: Int) = Unit
        }, stage.release.size) }
        if (actual != (stage.release.size to stage.release.hash)) reject("El archivo temporal cambió.")
        verify(ctx, stage.apk, stage.release, stage.trust)
    }
    fun now(): Long = System.currentTimeMillis() / 1000
}
