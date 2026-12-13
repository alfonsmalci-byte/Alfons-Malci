package org.luna.files

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream

class FileRulesTest {
    @Test fun categoriesUseExtensionsAndFallback() {
        assertEquals(Category.APK, category("Luna.APK", RAW))
        assertEquals(Category.MODEL, category("model.GGUF", RAW))
        assertEquals(Category.VIDEO, category("sinextension", "video/mp4"))
        assertEquals(Category.IMAGE, category("Mi foto.jpeg", RAW))
        assertEquals(Category.DOC, category("Nota.pdf", RAW))
        assertEquals(Category.ZIP, category("Todo.zip", RAW))
    }
    @Test fun namesCannotEscapeDirectoryOrHideFormatControls() {
        listOf("", " ", "../secret", ".", "..", "a\\b", "hola\n", "a\u0000b", "a\u202eb",
            "x".repeat(121)).forEach { assertThrows(FileProblem::class.java) { safeName(it) } }
        assertEquals("Árbol", safeName("A\u0301rbol"))
        assertEquals(fold("a\u0301RBOL"), fold("Árbol"))
    }
    @Test fun hashMatchesBytesAndDistinguishesSameSize() {
        val known = "abc".encodeToByteArray()
        val out = ByteArrayOutputStream()
        val abc = fingerprint(ByteArrayInputStream(known), 3, out)
        val xyz = fingerprint(ByteArrayInputStream("xyz".encodeToByteArray()), 3)
        assertEquals("abc", out.toString("UTF-8"))
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", abc.sha)
        assertEquals(listOf(listOf("one", "copy")), groupDuplicates(listOf("one" to abc, "copy" to abc, "other" to xyz)))
    }
    @Test fun readsAtMostOneByteBeyondTheBound() {
        val i = ByteArrayInputStream(ByteArray(128))
        assertThrows(FileProblem::class.java) { fingerprint(i, 2) }
        assertEquals(125, i.available())
    }
}
