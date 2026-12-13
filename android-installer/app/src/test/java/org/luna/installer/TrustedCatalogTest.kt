package org.luna.installer

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.Signature
import java.util.Base64

class TrustedCatalogTest {
    private val now = 1_800_000_000L
    private companion object {
        val key: KeyPair by lazy { KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair() }
    }

    private fun row(id: String = "installer"): JSONObject {
        val self = id == "installer"
        return JSONObject().put("id", id).put("title", if (self) "LUNA Installer" else "Luna Autónoma")
            .put("packageName", if (self) INSTALLER_PACKAGE else LUNA_PACKAGE)
            .put("versionCode", 2L).put("versionName", "1.1.0")
            .put("apkSha256", "a".repeat(64)).put("apkSize", 128L)
            .put("tag", "installer-v1.1.0").put("asset", if (self) "LUNA-Installer.apk" else APK_NAME)
    }

    private fun body(vararg rows: JSONObject): JSONObject = JSONObject().put("schema", 1)
        .put("issuedAt", now - 60).put("expiresAt", now + 60).put("entries", JSONArray(rows.toList()))

    private fun signature(payload: ByteArray): ByteArray = Signature.getInstance("SHA256withRSA").apply {
        initSign(key.private); update(payload)
    }.sign()

    private fun parse(payload: ByteArray, sig: ByteArray = signature(payload)): List<CatalogEntry> =
        TrustedCatalog.parse(payload, sig, Base64.getEncoder().encodeToString(key.public.encoded), now)

    @Test fun signedEmptyAndBothKnownPackages() {
        assertEquals(0, parse(body().toString().toByteArray()).size)
        val rows = parse(body(row(), row("luna")).toString().toByteArray())
        assertEquals(listOf(INSTALLER_PACKAGE, LUNA_PACKAGE), rows.map { it.release.pkg })
        assertEquals("LUNA-Installer.apk", rows.first().asset)
    }

    @Test fun rejectsTamperingAndExpiredWindow() {
        val good = body(row()).toString().toByteArray()
        val tampered = body(row().put("versionCode", 3)).toString().toByteArray()
        assertThrows(ReleaseRejected::class.java) { parse(tampered, signature(good)) }
        val expired = body(row()).put("expiresAt", now).toString().toByteArray()
        assertThrows(ReleaseRejected::class.java) { parse(expired) }
    }

    @Test fun rejectsForeignTargetsDuplicateRowsAndUrls() {
        val cases = listOf(
            body(row("doctor")),
            body(row(), row()),
            body(row().put("tag", "../x")),
            body(row().put("asset", "https://example.com/LUNA-Installer.apk")),
            body(row().put("packageName", LUNA_PACKAGE)),
            body(row().put("versionCode", "2")),
            body(row().put("apkSize", MAX_APK + 1))
        )
        for (case in cases) assertThrows(ReleaseRejected::class.java) { parse(case.toString().toByteArray()) }
    }
}
