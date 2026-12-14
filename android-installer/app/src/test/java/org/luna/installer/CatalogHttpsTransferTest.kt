package org.luna.installer

import com.sun.net.httpserver.HttpsConfigurator
import com.sun.net.httpserver.HttpsServer
import java.io.File
import java.io.IOException
import java.net.InetSocketAddress
import java.net.Proxy
import java.net.URI
import java.security.KeyStore
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManagerFactory
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class CatalogHttpsTransferTest {
    @Rule @JvmField val folder = TemporaryFolder()

    private fun localTls(): Pair<SSLContext, SSLContext> {
        val privateStore = File(folder.root, "test-fixture.p12")
        val password = "isolated-tls-fixture".toCharArray()
        val keytool = File(System.getProperty("java.home"), "bin/keytool")
        val process = ProcessBuilder(keytool.path, "-genkeypair", "-keyalg", "RSA", "-keysize", "2048",
            "-alias", "local-test", "-dname", "CN=127.0.0.1", "-ext", "SAN=IP:127.0.0.1",
            "-validity", "1", "-storetype", "PKCS12", "-keystore", privateStore.path,
            "-storepass", String(password)).redirectErrorStream(true).start()
        if (!process.waitFor(20, TimeUnit.SECONDS)) {
            process.destroyForcibly()
            throw IllegalStateException("keytool timed out")
        }
        check(process.exitValue() == 0) { process.inputStream.bufferedReader().readText() }
        val ks = KeyStore.getInstance("PKCS12").apply { privateStore.inputStream().use { load(it, password) } }
        val km = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm()).apply { init(ks, password) }
        val trust = KeyStore.getInstance("PKCS12").apply {
            load(null, null)
            setCertificateEntry("local-test", ks.getCertificate("local-test"))
        }
        val tm = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm()).apply { init(trust) }
        return SSLContext.getInstance("TLS").apply { init(km.keyManagers, null, null) } to
            SSLContext.getInstance("TLS").apply { init(null, tm.trustManagers, null) }
    }

    @Test(timeout = 120_000L)
    fun realTlsInterruptionThenExactRangeWithNearThresholdSpace() {
        val size = 97L * 1024 * 1024
        val cut = 12L * 1024 * 1024
        val fixture = ByteArray(65_521) { ((it % 239 + it / 239) % 251).toByte() }
        fun visit(start: Long, end: Long, use: (Int, Int) -> Unit) {
            var next = start
            while (next < end) {
                val at = (next % fixture.size).toInt()
                val take = minOf((end - next).toInt(), fixture.size - at)
                use(at, take)
                next += take
            }
        }
        val m = MessageDigest.getInstance("SHA-256")
        visit(0, size) { at, count -> m.update(fixture, at, count) }
        val hash = m.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
        val key = "a".repeat(64)
        val part = File(folder.root, "luna-" + key + ".part")
        val (serverTls, clientTls) = localTls()
        val server = HttpsServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        val requests = AtomicInteger()
        val observedRange = AtomicReference<String>()
        val observedIdentity = AtomicReference<String>()
        server.httpsConfigurator = HttpsConfigurator(serverTls)
        server.createContext("/Luna.apk") { exchange ->
            val n = requests.incrementAndGet()
            try {
                if (n == 1) {
                    exchange.responseHeaders.set("Connection", "close")
                    exchange.sendResponseHeaders(200, size)
                    try { visit(0, cut) { at, count -> exchange.responseBody.write(fixture, at, count) } }
                    finally { exchange.close() }
                } else {
                    val range = exchange.requestHeaders.getFirst("Range") ?: ""
                    observedRange.set(range)
                    observedIdentity.set(exchange.requestHeaders.getFirst("Accept-Encoding"))
                    val start = range.removePrefix("bytes=").removeSuffix("-").toLongOrNull() ?: -1
                    if (start !in 1 until size) exchange.sendResponseHeaders(400, -1)
                    else {
                        exchange.responseHeaders.set("Content-Range", "bytes " + start + "-" + (size - 1) + "/" + size)
                        exchange.sendResponseHeaders(206, size - start)
                        visit(start, size) { at, count -> exchange.responseBody.write(fixture, at, count) }
                    }
                }
            } finally { exchange.close() }
        }
        server.start()
        try {
            val url = URI("https://127.0.0.1:" + server.address.port + "/Luna.apk")
            val networkAllowed = AtomicBoolean(true)
            val transfer = CatalogHttpsTransport(url, size, networkAllowed::get, { uri ->
                (uri.toURL().openConnection(Proxy.NO_PROXY) as HttpsURLConnection).apply {
                    sslSocketFactory = clientTls.socketFactory
                }
            }, { uri, _, _ -> uri == url })
            val budget = CatalogResume.requiredFreeBytes(size, 0)
            fun runCopy() = CatalogResume.copy(folder.root, key, size, hash, 512L * 1024 * 1024,
                transfer::resume, freeSpace = { budget - part.length() })
            assertThrows(IOException::class.java) { runCopy() }
            val saved = part.length()
            assertTrue("Real TLS connection must leave part of the transfer", saved in 1..cut)
            networkAllowed.set(false)
            assertThrows(CatalogRangePolicy.Metered::class.java) { runCopy() }
            assertEquals(1, requests.get())
            assertEquals(saved, part.length())
            networkAllowed.set(true)
            assertEquals(size, runCopy().length())
            assertEquals("bytes=" + saved + "-", observedRange.get())
            assertEquals("identity", observedIdentity.get())
            assertEquals(2, requests.get())
        } finally { server.stop(0) }
    }
}
