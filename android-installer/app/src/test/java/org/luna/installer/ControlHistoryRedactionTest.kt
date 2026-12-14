package org.luna.installer

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class ControlHistoryRedactionTest {
    @Test fun safeKnownAppAndOutcome() {
        val row = ControlHistoryRedaction.event(42, 1000, FILES_PACKAGE, "Actualizado")
        assertEquals(42L, row.id)
        assertEquals(1000L, row.at)
        assertEquals("update", row.kind)
        assertEquals("Actualización completada", row.title)
        assertEquals("LUNA Files · Android confirmó la versión y el certificado.", row.detail)
    }
    @Test fun neverExportsUntrustedStoredText() {
        val row = ControlHistoryRedaction.event(42, 1000, "/private/path", "secret-token")
        assertEquals("event", row.kind)
        assertFalse(row.title.contains("secret"))
        assertFalse(row.detail.contains("/private"))
    }

    @Test fun exposesMeteredPauseAsFixedPendingLabelOnly() {
        val row = ControlHistoryRedaction.event(42, 1000, LUNA_PACKAGE, CatalogRangePolicy.PAUSED)
        assertEquals("pending", row.kind)
        assertEquals("Descarga pausada", row.title)
        assertEquals("Luna Autónoma · Installer puede retomar la descarga en una red apta.", row.detail)
    }
}
