package org.luna.installer

import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

class PreparedCatalogPublicTest {
    @Test fun exactPublicSignedFeedIsReadableByPreparedBridge() {
        assumeTrue(System.getenv("LUNA_INSTALLER_PUBLIC_FEED_TEST") == "1")
        assertTrue(BuildConfig.CATALOG_V4_BRIDGE)
        assertFalse(BuildConfig.MANIFEST_SPKI.isBlank())
        val result = TrustedCatalog.fetch()
        assertTrue(result.isNotEmpty())
        assertTrue(result.all { it.schema == 3 })
        assertEquals(setOf("files", "control", "installer"), result.map { it.id }.toSet())
        println("LUNA_PUBLIC_BRIDGE_SIGNED_V3_READ=PASS")
    }
}
