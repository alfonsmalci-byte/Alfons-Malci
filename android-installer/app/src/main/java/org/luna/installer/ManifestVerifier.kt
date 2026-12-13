package org.luna.installer

import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.charset.CodingErrorAction
import java.security.KeyFactory
import java.security.MessageDigest
import java.security.Signature
import java.security.interfaces.RSAPublicKey
import java.security.spec.X509EncodedKeySpec
import java.util.Base64

internal const val MAX_APK = 96L * 1024 * 1024
internal const val MAX_MANIFEST = 8192L
internal const val MAX_SIGNATURE = 1024L
internal const val MAX_BUNDLE = MAX_APK + 2L * 1024 * 1024

internal const val LUNA_PACKAGE = "org.luna.autonoma"
internal const val LUNA_CERT = "32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88"
internal const val QA_PACKAGE = "org.luna.installer.fixture"
internal val HEX = Regex("[0-9a-f]{64}")
internal val VERSION = Regex("[A-Za-z0-9][A-Za-z0-9.+_-]{0,47}")
internal const val MANIFEST_NAME = "luna-manifest.json"
internal const val SIGNATURE_NAME = "luna-manifest.sig"
internal const val APK_NAME = "Luna.apk"

internal data class Trust(val pkg: String, val key: String, val cert: String)
internal data class Release(val pkg: String, val code: Long, val version: String, val hash: String,
                            val size: Long, val expires: Long)
internal class ReleaseRejected(message: String) : IllegalArgumentException(message)
internal fun reject(message: String): Nothing = throw ReleaseRejected(message)
internal fun hash(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256")
    .digest(bytes).joinToString("") { "%02x".format(it.toInt() and 255) }

internal object ManifestVerifier {
    private val fields = setOf("schema", "packageName", "versionCode", "versionName", "apkSha256", "apkSize", "issuedAt", "expiresAt")
    fun read(manifest: ByteArray, sig: ByteArray, trust: Trust, now: Long): Release {
        if (manifest.size.toLong() !in 1..MAX_MANIFEST || sig.size.toLong() !in 1..MAX_SIGNATURE)
            reject("Manifiesto o firma fuera de límite.")
        if (trust.key.isEmpty()) reject("No se ha configurado la clave pública de publicaciones.")
        val valid = runCatching {
            val der = Base64.getDecoder().decode(trust.key)
            val pub = KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(der)) as RSAPublicKey
            require(pub.modulus.bitLength() in 2048..8192)
            Signature.getInstance("SHA256withRSA").apply { initVerify(pub); update(manifest) }.verify(sig)
        }.getOrDefault(false)
        if (!valid) reject("Firma del manifiesto no válida.")
        val json = try {
            val input = Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(manifest)).toString()
            JSONObject(input)
        } catch (_: Exception) { reject("Formato de manifiesto no válido.") }
        if (json.keys().asSequence().toSet() != fields) reject("Campos de manifiesto no válidos.")
        fun number(key: String) = when (val value = json.opt(key)) {
            is Int -> value.toLong()
            is Long -> value
            else -> reject("Formato de versión no válido.")
        }
        fun string(key: String) = json.opt(key) as? String ?: reject("Formato de manifiesto no válido.")
        val pkg = string("packageName")
        if (number("schema") != 1L || pkg != trust.pkg) reject("El paquete no pertenece a Luna autorizada.")
        val code = number("versionCode")
        val version = string("versionName")
        val checksum = string("apkSha256")
        val size = number("apkSize")
        val issued = number("issuedAt")
        val expires = number("expiresAt")
        if (code !in 1..Int.MAX_VALUE.toLong() || !VERSION.matches(version) || !HEX.matches(checksum) || size !in 1..MAX_APK)
            reject("Datos de APK fuera de límite.")
        if (issued !in (now - 31L * 86400)..(now + 300) || expires <= now ||
            expires <= issued || expires > issued + 31L * 86400) reject("La publicación ha caducado o su fecha no es válida.")
        return Release(pkg, code, version, checksum, size, expires)
    }
}
