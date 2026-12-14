package org.luna.installer

import java.io.FilterInputStream
import java.io.IOException
import java.io.InputStream

/** Check HTTP metadata before opening/replacing any authenticated private bytes. */
internal object CatalogRangePolicy {
    private val RANGE = Regex("bytes ([0-9]{1,10})-([0-9]{1,10})/([0-9]{1,10})")
    const val PAUSED = "Descarga pausada"
    const val PAUSED_HELP = "Conéctate a una red sin límite de datos y vuelve a elegir Luna en el catálogo."
    class Metered : IOException(PAUSED + ". " + PAUSED_HELP)
    class Unsatisfied : IOException("El servidor ya no acepta el tramo guardado.")
    class Invalid : IOException("El servidor no entregó el tramo ni el tamaño esperado.")
    data class Accepted(val start: Long, val endExclusive: Long, val total: Long)

    fun check(offset: Long, size: Long, status: Int, range: String?, length: Long?, encoding: String?): Accepted {
        require(offset in 0 until size && size in 1..512L * 1024 * 1024)
        if (encoding != null && !encoding.equals("identity", true)) throw Invalid()
        if (status == 416) throw Unsatisfied()
        if (status == 200) {
            if (range != null || (length != null && length != size)) throw Invalid()
            return Accepted(0, size, size)
        }
        if (status != 206) throw Invalid()
        val g = range?.let { RANGE.matchEntire(it)?.groupValues } ?: throw Invalid()
        val first = g[1].toLong()
        val last = g[2].toLong()
        val total = g[3].toLong()
        if (first != offset || total != size || last != size - 1 ||
            (length != null && length != size - offset)) throw Invalid()
        return Accepted(first, last + 1, total)
    }

    /** Caller binds the HTTP request to the same Android Network checked here. */
    fun guarded(input: InputStream, allowed: () -> Boolean): InputStream = object : FilterInputStream(input) {
        private inline fun <T> whileEligible(read: () -> T): T {
            if (!allowed()) throw Metered()
            val result = read()
            // The read can block. Do not return or persist the new block if eligibility
            // ceased while it was in flight on the already bound network.
            if (!allowed()) throw Metered()
            return result
        }

        override fun read(): Int = whileEligible { super.read() }
        override fun read(b: ByteArray, off: Int, len: Int): Int =
            whileEligible { super.read(b, off, len) }
        override fun skip(n: Long): Long = whileEligible { super.skip(n) }
    }
}
