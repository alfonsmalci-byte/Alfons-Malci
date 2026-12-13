package org.luna.installer

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.Assert.assertThrows
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.Signature
import java.util.Base64

class ManifestVerifierTest {
    companion object {
        private val keys: KeyPair = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
        private val wrong: KeyPair = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
        private val trust = Trust("org.luna.autonoma", Base64.getEncoder().encodeToString(keys.public.encoded), "a".repeat(64))
        private const val now = 1_800_000_000L
    }
    private fun manifest() = JSONObject().put("schema", 1).put("packageName", trust.pkg)
        .put("versionCode", 7).put("versionName", "1.2.4").put("apkSha256", "0".repeat(64))
        .put("apkSize", 26000).put("issuedAt", now - 60).put("expiresAt", now + 1360)
    private fun sign(bytes: ByteArray, pair: KeyPair = keys) = Signature.getInstance("SHA256withRSA").apply {
        initSign(pair.private)
        update(bytes)
    }.sign()
    private fun checked(json: JSONObject): Release = json.toString().encodeToByteArray().let {
        ManifestVerifier.read(it, sign(it), trust, now)
    }

    @Test fun signedManifest() {
        val record = checked(manifest())
        assertEquals(7L, record.code)
        assertEquals(26_000L, record.size)
        assertEquals(trust.pkg, record.pkg)
    }
    @Test fun signatureCoversExactBytes() {
        val good = manifest().toString().encodeToByteArray()
        val signature = sign(good)
        val edited = manifest().put("versionCode", 8).toString().encodeToByteArray()
        assertThrows(ReleaseRejected::class.java) { ManifestVerifier.read(edited, signature, trust, now) }
        assertThrows(ReleaseRejected::class.java) { ManifestVerifier.read(good, sign(good, wrong), trust, now) }
        assertThrows(ReleaseRejected::class.java) { ManifestVerifier.read(good, signature, trust.copy(key = ""), now) }
    }
    @Test fun rejectsEvenValidlySignedInvalidRecords() {
        listOf(
            manifest().put("schema", 2),
            manifest().put("packageName", "other.pkg"),
            manifest().put("versionCode", -1),
            manifest().put("versionCode", 1.5),
            manifest().put("versionCode", "7"),
            manifest().put("versionName", "../filename"),
            manifest().put("apkSha256", "A".repeat(64)),
            manifest().put("apkSize", MAX_APK + 1),
            manifest().put("issuedAt", now + 301),
            manifest().put("expiresAt", now),
            manifest().put("expiresAt", Long.MAX_VALUE),
            manifest().put("other", false),
        ).forEach { bad -> assertThrows(ReleaseRejected::class.java) { checked(bad) } }
    }
}
