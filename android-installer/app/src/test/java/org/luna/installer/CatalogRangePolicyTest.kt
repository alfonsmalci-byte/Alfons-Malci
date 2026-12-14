package org.luna.installer

import java.io.ByteArrayInputStream
import org.junit.Assert.*
import org.junit.Test

class CatalogRangePolicyTest {
    @Test fun exactPartialAndCompleteResponses() {
        assertEquals(CatalogRangePolicy.Accepted(2, 10, 10),
            CatalogRangePolicy.check(2, 10, 206, "bytes 2-9/10", 8, "identity"))
        assertEquals(CatalogRangePolicy.Accepted(0, 10, 10),
            CatalogRangePolicy.check(2, 10, 200, null, 10, null))
        assertThrows(CatalogRangePolicy.Unsatisfied::class.java) {
            CatalogRangePolicy.check(2, 10, 416, "bytes */10", null, null)
        }
    }

    @Test fun rejectsWrongSpanAndTransparentDecompressionBeforeRead() {
        for (invalid in listOf("bytes 1-9/10", "bytes 2-8/10", "bytes 2-9/11", "bytes 2-9/*")) {
            assertThrows(CatalogRangePolicy.Invalid::class.java) {
                CatalogRangePolicy.check(2, 10, 206, invalid, null, null)
            }
        }
        assertThrows(CatalogRangePolicy.Invalid::class.java) {
            CatalogRangePolicy.check(2, 10, 206, "bytes 2-9/10", 8, "gzip")
        }
        assertThrows(CatalogRangePolicy.Invalid::class.java) {
            CatalogRangePolicy.check(2, 10, 200, null, 8, null)
        }
    }

    @Test fun meteredHandoverDoesNotConsumeMorePayload() {
        val input = ByteArrayInputStream(byteArrayOf(1,2,3))
        var allowed = true
        CatalogRangePolicy.guarded(input) { allowed }.use { checked ->
            assertEquals(1, checked.read())
            allowed = false
            assertThrows(CatalogRangePolicy.Metered::class.java) { checked.read(ByteArray(2)) }
            assertEquals(2, input.available())
            allowed = true
            assertEquals(2, checked.read(ByteArray(2), 0, 2))
        }
    }

    @Test fun changingNetworkDuringReadDoesNotReturnThatBlock() {
        var allowed = true
        val transport = object : ByteArrayInputStream(byteArrayOf(1, 2, 3)) {
            override fun read(b: ByteArray, off: Int, len: Int): Int {
                val consumed = super.read(b, off, len)
                allowed = false
                return consumed
            }
        }
        val checked = CatalogRangePolicy.guarded(transport) { allowed }
        val observed = java.io.ByteArrayOutputStream()
        val buffer = ByteArray(3)
        assertThrows(CatalogRangePolicy.Metered::class.java) {
            val count = checked.read(buffer, 0, 3)
            observed.write(buffer, 0, count)
        }
        assertEquals(0, observed.size())
    }
}
