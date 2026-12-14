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

    private fun parse(payload: ByteArray, sig: ByteArray = signature(payload), schema: Int = 1): List<CatalogEntry> =
        TrustedCatalog.parse(payload, sig, Base64.getEncoder().encodeToString(key.public.encoded), now, schema)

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
    @Test fun v2AddsOnlyPinnedFilesWhileV1IsCompatible() {
        val files = row("files").put("title", "LUNA Files").put("packageName", FILES_PACKAGE)
            .put("asset", "LUNA-Files.apk").put("versionCode", 1)
        val legacy = body(row()).toString().toByteArray()
        assertEquals(INSTALLER_PACKAGE, parse(legacy).single().release.pkg)
        val wrongVersion = body(files).toString().toByteArray()
        assertThrows(ReleaseRejected::class.java) { parse(wrongVersion) }
        val v2 = body(row(), row("luna"), files).put("schema", 2).toString().toByteArray()
        assertEquals(listOf(INSTALLER_PACKAGE, LUNA_PACKAGE, FILES_PACKAGE),
            parse(v2, schema = 2).map { it.release.pkg })
        assertThrows(ReleaseRejected::class.java) { parse(v2) }
        assertThrows(ReleaseRejected::class.java) { parse(legacy, schema = 2) }
        for (invalid in listOf(
            JSONObject(files.toString()).put("asset", "Luna.apk"),
            JSONObject(files.toString()).put("packageName", LUNA_PACKAGE),
            JSONObject(files.toString()).put("id", "doctor")
        )) {
            val payload = body(invalid).put("schema", 2).toString().toByteArray()
            assertThrows(ReleaseRejected::class.java) { parse(payload, schema = 2) }
        }
    }

    @Test fun v3PermitsControlWithoutChangingOlderFeeds() {
        val control = row("control").put("title", "LUNA Control").put("packageName", CONTROL_PACKAGE)
            .put("asset", "LUNA-Control.apk").put("versionCode", 1)
        val files = row("files").put("title", "LUNA Files").put("packageName", FILES_PACKAGE)
            .put("asset", "LUNA-Files.apk").put("versionCode", 1)
        val v3 = body(row(), row("luna"), files, control).put("schema", 3).toString().toByteArray()
        assertEquals(listOf(INSTALLER_PACKAGE, LUNA_PACKAGE, FILES_PACKAGE, CONTROL_PACKAGE),
            parse(v3, schema = 3).map { it.release.pkg })
        assertThrows(ReleaseRejected::class.java) { parse(v3, schema = 2) }
        val invalidV2 = body(row(), control).put("schema", 2).toString().toByteArray()
        assertThrows(ReleaseRejected::class.java) { parse(invalidV2, schema = 2) }
        val wrongAsset = body(control.put("asset", "LUNA-Files.apk")).put("schema", 3).toString().toByteArray()
        assertThrows(ReleaseRejected::class.java) { parse(wrongAsset, schema = 3) }
    }


    @Test fun v4OnlyAllowsTheBundledCoreToExceedLegacyLimit() {
        val candidate = row("luna").put("versionCode", 6).put("versionName", "1.3.0")
            .put("apkSize", 513445678L)
        val files = row("files").put("packageName", FILES_PACKAGE).put("asset", "LUNA-Files.apk").put("versionCode", 1)
        val control = row("control").put("packageName", CONTROL_PACKAGE).put("asset", "LUNA-Control.apk").put("versionCode", 1)
        val companions = listOf(row().put("versionCode", 4), files, control)
        fun payload(changed: JSONObject, v: Int): ByteArray {
            val changedId = changed.getString("id")
            val full = if (changedId == "luna") companions + changed
                       else companions.map { if (it.getString("id") == changedId) changed else it } + candidate
            return body(*full.toTypedArray()).put("schema", v).toString().toByteArray()
        }
        val complete = payload(candidate, 4)
        val entries = parse(complete, schema = 4)
        assertEquals(listOf("installer", "files", "control", "luna"), entries.map { it.id })
        assertEquals(513445678L, entries.last().release.size)
        assertThrows(ReleaseRejected::class.java) {
            parse(body(candidate).put("schema", 4).toString().toByteArray(), schema = 4)
        }
        assertThrows(ReleaseRejected::class.java) { parse(complete, byteArrayOf(), 4) }
        assertThrows(ReleaseRejected::class.java) { parse(payload(candidate, 3), schema = 3) }
        val tampered = payload(JSONObject(candidate.toString()).put("apkSize", 513445679L), 4)
        assertThrows(ReleaseRejected::class.java) { parse(tampered, signature(payload(candidate, 4)), 4) }
        for (invalid in listOf(
            JSONObject(candidate.toString()).put("versionCode", 5),
            JSONObject(candidate.toString()).put("packageName", INSTALLER_PACKAGE),
            JSONObject(candidate.toString()).put("asset", "LUNA-Installer.apk"),
            JSONObject(candidate.toString()).put("apkSize", TrustedCatalog.QA_MAX_CORE_APK + 1),
            row().put("apkSize", MAX_APK + 1),
            row("files").put("packageName", FILES_PACKAGE).put("asset", "LUNA-Files.apk").put("apkSize", MAX_APK + 1),
            row("control").put("packageName", CONTROL_PACKAGE).put("asset", "LUNA-Control.apk").put("apkSize", MAX_APK + 1)
        )) {
            assertThrows(ReleaseRejected::class.java) { parse(payload(invalid, 4), schema = 4) }
        }
    }

    @Test fun signedBootstrapKeepsCompanionRowsAndDoesNotDowngradeOnInvalidNewFeed() {
        val bridge = row().put("versionCode", 5).put("versionName", "1.1.3-bridge-qa")
        val files = row("files").put("packageName", FILES_PACKAGE).put("asset", "LUNA-Files.apk").put("versionCode", 1)
        val control = row("control").put("packageName", CONTROL_PACKAGE).put("asset", "LUNA-Control.apk").put("versionCode", 1)
        val core = row("luna").put("versionCode", 6).put("versionName", "1.3.0").put("apkSize", 513445678L)
        val legacy = body(bridge, files, control).put("schema", 3).toString().toByteArray()
        val full = body(bridge, files, control, core).put("schema", 4).toString().toByteArray()
        val calls = mutableListOf<Int>()
        fun query(optIn: Boolean, state: String): List<CatalogEntry> = TrustedCatalog.selectFeed(optIn) { v ->
            calls.add(v)
            when {
                v == 3 -> parse(legacy, schema = 3)
                v != 4 -> throw AssertionError("Unexpected fallback: $v")
                state == "missing" -> throw TrustedCatalog.CatalogIndexMissing()
                state == "unsigned" -> parse(full, byteArrayOf(), 4)
                state == "expired" -> parse(body(bridge, files, control, core).put("schema", 4)
                    .put("expiresAt", now).toString().toByteArray(), schema = 4)
                state == "incomplete" -> parse(body(bridge, files, core).put("schema", 4)
                    .toString().toByteArray(), schema = 4)
                else -> parse(full, schema = 4)
            }
        }
        val preBridge = query(false, "valid")
        assertEquals(listOf(3), calls.toList())
        assertEquals(listOf("installer", "files", "control"), preBridge.map { it.id })
        assertEquals(5L, preBridge.first().release.code)
        calls.clear()
        assertEquals(preBridge, query(true, "missing"))
        assertEquals(listOf(4, 3), calls.toList())
        calls.clear()
        assertEquals(preBridge.map { it.release } + listOf(parse(full, schema = 4).last().release),
            query(true, "valid").map { it.release })
        assertEquals(listOf(4), calls.toList())
        for (state in listOf("unsigned", "expired", "incomplete")) {
            calls.clear()
            assertThrows(ReleaseRejected::class.java) { query(true, state) }
            assertEquals(listOf(4), calls.toList())
        }
    }
}
