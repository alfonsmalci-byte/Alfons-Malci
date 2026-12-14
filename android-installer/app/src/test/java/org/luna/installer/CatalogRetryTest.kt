package org.luna.installer

import java.io.File
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class CatalogRetryTest {
    @Rule @JvmField val folder = TemporaryFolder()
    private val now = 1_800_000_000_000L
    private val key = "a".repeat(64)

    @Test fun exactIdentityCanReuseAndDoesNotRenewItsLifetime() {
        val source = folder.newFile("partial").apply { writeText("fixture") }
        val slot = CatalogRetry.slot(folder.root, 6, key, now)
        CatalogRetry.promote(source, slot, now)
        assertFalse(source.exists())
        assertEquals("fixture", CatalogRetry.slot(folder.root, 6, key, now+60).readText())
        assertEquals(now, slot.lastModified())
        assertFalse(CatalogRetry.slot(folder.root, 6, key, now+CatalogRetry.MAX_AGE_MS+1).exists())
    }

    @Test fun replacesOnlyAnOldManagedCopyAndDropsOnlyInstalledVersionOnSuccess() {
        val old = CatalogRetry.slot(folder.root, 6, key, now)
        CatalogRetry.promote(folder.newFile("previous").apply { writeText("old") }, old, now)
        val other = File(old.parentFile, "not-a-managed-file.apk").apply { writeText("unrelated") }
        val next = CatalogRetry.slot(folder.root, 7, "b".repeat(64), now+1)
        assertFalse(old.exists())
        CatalogRetry.promote(folder.newFile("next").apply { writeText("new") }, next, now+1)
        CatalogRetry.clean(folder.root, now+2, 6)
        assertEquals("new", next.readText())
        CatalogRetry.clean(folder.root, now+3, 7)
        assertFalse(next.exists())
        assertEquals("unrelated", other.readText())
    }
}
