package org.luna.installer

import java.io.ByteArrayInputStream
import java.io.EOFException
import java.io.File
import java.security.MessageDigest
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class CatalogResumeTest {
    @Rule @JvmField val folder = TemporaryFolder()
    private val payload = ByteArray(150_000) { (it % 239).toByte() }
    private val key = "a".repeat(64)
    private val size = payload.size.toLong()
    private val hash = MessageDigest.getInstance("SHA-256").digest(payload)
        .joinToString("") { "%02x".format(it.toInt() and 255) }

    private fun open(start: Long, bytes: ByteArray, total: Long = size, end: Long = size) =
        CatalogResume.Source(ByteArrayInputStream(bytes), start, end, total)
    private fun copy(source: (Long) -> CatalogResume.Source): File =
        CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024, source)
    private fun partial(): File = File(folder.root, "luna-" + key + ".part")

    @Test fun resumesExactRemainingRangeAfterInterruption() {
        assertThrows(EOFException::class.java) {
            copy { offset ->
                assertEquals(0L, offset)
                open(0, payload.copyOfRange(0, 100_000))
            }
        }
        assertEquals(100_000L, partial().length())
        val done = copy { offset ->
            assertEquals(100_000L, offset)
            open(offset, payload.copyOfRange(offset.toInt(), payload.size))
        }
        assertArrayEquals(payload, done.readBytes())
        assertArrayEquals(payload, copy { fail("Complete verified file should not fetch again"); error("unused") }.readBytes())
    }

    @Test fun safelyRestartsWhenOriginReturnsCompleteBody() {
        partial().writeBytes(byteArrayOf(1,2,3))
        val done = copy { offset ->
            assertEquals(3L, offset)
            open(0, payload)
        }
        assertArrayEquals(payload, done.readBytes())
    }

    @Test fun refusesUnmatchedOffsetsSizesAndCorruptedPrefix() {
        partial().writeBytes(byteArrayOf(1,2,3))
        assertThrows(IllegalArgumentException::class.java) { copy { open(2, payload) } }
        assertFalse(partial().exists())
        assertThrows(IllegalArgumentException::class.java) { copy { open(0, payload, size+1) } }
        assertFalse(partial().exists())
        assertThrows(IllegalArgumentException::class.java) { copy { open(0, payload + byteArrayOf(1)) } }
        assertFalse(partial().exists())
        partial().writeBytes(byteArrayOf(99))
        assertThrows(IllegalArgumentException::class.java) { copy { open(1, payload.copyOfRange(1, payload.size)) } }
        assertFalse(partial().exists())
    }

    @Test fun resumesNearFreshThresholdWithoutCountingSavedBytesTwice() {
        val apkBytes = 513_445_678L
        val existing = 400L * 1024 * 1024
        val fresh = CatalogResume.requiredFreeBytes(apkBytes, 0)
        assertEquals(1_674_554_762L, fresh)
        assertEquals(fresh - existing, CatalogResume.requiredFreeBytes(apkBytes, existing))

        val initial = CatalogResume.requiredFreeBytes(size, 0)
        fun withDiskBudget(source: (Long) -> CatalogResume.Source) =
            CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024, source,
                freeSpace = { initial - partial().length() })
        assertThrows(EOFException::class.java) {
            withDiskBudget { open(0, payload.copyOfRange(0, 100_000)) }
        }
        assertEquals(100_000L, partial().length())
        val done = withDiskBudget { offset ->
            assertEquals(100_000L, offset)
            open(offset, payload.copyOfRange(offset.toInt(), payload.size))
        }
        assertArrayEquals(payload, done.readBytes())
    }

    @Test fun missingOrUnrelatedCacheDoesNotBuySpace() {
        val low = CatalogResume.requiredFreeBytes(size, 0) - 1
        val unrelated = File(folder.root, "luna-" + "c".repeat(64) + ".part")
        unrelated.writeBytes(payload)
        val before = unrelated.readBytes()
        assertThrows(java.io.IOException::class.java) {
            CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024,
                source = { throw AssertionError("Low-space check must run before HTTP") },
                freeSpace = { low })
        }
        assertFalse(partial().exists())
        assertArrayEquals(before, unrelated.readBytes())
    }

    @Test fun cachePurgedWhileWaitingForRangeMustNotCreateSparsePrefix() {
        partial().writeBytes(payload.copyOfRange(0, 100_000))
        assertThrows(java.io.IOException::class.java) {
            copy { offset ->
                assertEquals(100_000L, offset)
                assertTrue(partial().delete())
                open(offset, payload.copyOfRange(offset.toInt(), payload.size))
            }
        }
        assertEquals(0L, partial().length())
        assertArrayEquals(payload, copy { offset ->
            assertEquals(0L, offset)
            open(0, payload)
        }.readBytes())
    }
    @Test fun retainsExactPrefixWhenAFullRestartWouldRunOutOfSpace() {
        val saved = payload.copyOfRange(0, 100_000)
        partial().writeBytes(saved)
        val resumeBudget = CatalogResume.requiredFreeBytes(size, saved.size.toLong())
        try {
            CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024,
                source = { offset ->
                    assertEquals(saved.size.toLong(), offset)
                    open(0, payload)
                },
                freeSpace = { resumeBudget })
            fail("A full restart cannot proceed with only the resume budget")
        } catch (_: java.io.IOException) { /* expected */ }
        assertArrayEquals(saved, partial().readBytes())
        val done = CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024,
            source = { offset ->
                assertEquals(saved.size.toLong(), offset)
                open(offset, payload.copyOfRange(offset.toInt(), payload.size))
            },
            freeSpace = { resumeBudget })
        assertArrayEquals(payload, done.readBytes())
    }

}
