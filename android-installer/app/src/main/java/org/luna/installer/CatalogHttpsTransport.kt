package org.luna.installer

import java.io.FilterInputStream
import java.io.IOException
import java.net.URI
import javax.net.ssl.HttpsURLConnection

/** Shared HTTPS and range path. In Android the connection is always created by the bound Network. */
internal class CatalogHttpsTransport(
    private val initial: URI,
    private val size: Long,
    private val allowed: () -> Boolean,
    private val connect: (URI) -> HttpsURLConnection,
    private val allowOrigin: (URI, Boolean, Boolean) -> Boolean = { url, github, asset ->
        (github || asset) && url.scheme == "https" && url.rawUserInfo == null &&
            url.rawFragment == null && url.port == -1 && url.normalize() == url
    }
) {
    fun resume(offset: Long): CatalogResume.Source =
        try { open(offset) }
        catch (unavailable: CatalogRangePolicy.Unsatisfied) {
            if (offset == 0L) throw unavailable
            // One reset only and only on the same eligible network. The private
            // prefix remains until the complete response is validated.
            open(0L)
        }

    private fun open(offset: Long): CatalogResume.Source {
        var url = initial
        var leftGithub = false
        repeat(5) {
            if (!allowed()) throw CatalogRangePolicy.Metered()
            val host = url.host ?: throw IOException("Origen de descarga no válido.")
            val github = host == "github.com" && !leftGithub && url == initial
            val asset = host == "objects.githubusercontent.com" || host == "release-assets.githubusercontent.com"
            if (!allowOrigin(url, github, asset)) throw IOException("Redirección a un origen no autorizado.")
            if (asset) leftGithub = true
            val conn = connect(url)
            var transferred = false
            try {
                conn.instanceFollowRedirects = false
                conn.connectTimeout = 12_000
                conn.readTimeout = 20_000
                conn.useCaches = false
                conn.setRequestProperty("Accept-Encoding", "identity")
                if (offset > 0) conn.setRequestProperty("Range", "bytes=$offset-")
                val status = conn.responseCode
                if (!allowed()) throw CatalogRangePolicy.Metered()
                if (status in setOf(301, 302, 303, 307, 308)) {
                    val location = conn.getHeaderField("Location") ?: throw IOException("Redirección incompleta.")
                    url = try { url.resolve(location) } catch (_: IllegalArgumentException) {
                        throw IOException("Redirección no válida.")
                    }
                } else {
                    val length = conn.getHeaderField("Content-Length")?.let {
                        it.toLongOrNull()?.takeIf { value -> value >= 0 } ?: throw CatalogRangePolicy.Invalid()
                    }
                    val bounds = CatalogRangePolicy.check(offset, size, status, conn.getHeaderField("Content-Range"),
                        length, conn.getHeaderField("Content-Encoding"))
                    val stream = CatalogRangePolicy.guarded(conn.inputStream, allowed)
                    val owned = object : FilterInputStream(stream) {
                        override fun close() {
                            try { super.close() } finally { conn.disconnect() }
                        }
                    }
                    transferred = true
                    return CatalogResume.Source(owned, bounds.start, bounds.endExclusive, bounds.total)
                }
            } finally { if (!transferred) conn.disconnect() }
        }
        throw IOException("Demasiadas redirecciones en la publicación.")
    }
}
