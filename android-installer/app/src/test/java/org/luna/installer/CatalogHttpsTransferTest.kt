package org.luna.installer

import java.io.File
import java.io.IOException
import java.net.InetAddress
import java.net.Proxy
import java.net.URI
import java.security.KeyStore
import java.security.MessageDigest
import java.util.Locale
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLServerSocket
import kotlin.concurrent.thread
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
        val server = (serverTls.serverSocketFactory.createServerSocket(
            0, 4, InetAddress.getByName("127.0.0.1")) as SSLServerSocket).apply { soTimeout = 35_000 }
        val requests = AtomicInteger()
        val observedRange = AtomicReference<String>()
        val observedIdentity = AtomicReference<String>()
        val failure = AtomicReference<Throwable>()
        val serving = thread(name = "luna-qa-loopback-tls", isDaemon = true) {
            try {
                repeat(2) { event ->
                    server.accept().use { socket ->
                        socket.soTimeout = 15_000
                        val reader = socket.getInputStream().bufferedReader(Charsets.US_ASCII)
                        check(reader.readLine() == "GET /Luna.apk HTTP/1.1")
                        val headers = mutableMapOf<String, String>()
                        var ended = false
                        repeat(32) {
                            if (!ended) {
                                val line = reader.readLine() ?: error("Truncated HTTP request")
                                if (line.isEmpty()) ended = true
                                else {
                                    val colon = line.indexOf(':')
                                    check(colon > 0)
                                    headers[line.substring(0, colon).lowercase(Locale.ROOT)] = line.substring(colon + 1).trim()
                                }
                            }
                        }
                        check(ended)
                        requests.incrementAndGet()
                        val out = socket.getOutputStream().buffered()
                        fun response(headersText: String, from: Long, until: Long) {
                            out.write(headersText.toByteArray(Charsets.US_ASCII))
                            visit(from, until) { at, count -> out.write(fixture, at, count) }
                            out.flush()
                        }
                        if (event == 0) {
                            // Advertise the full APK, then terminate the TLS connection after the prefix.
                            response("HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: " + size + "\r\n\r\n", 0, cut)
                        } else {
                            val range = headers["range"].orEmpty()
                            observedRange.set(range)
                            observedIdentity.set(headers["accept-encoding"])
                            val offset = range.removePrefix("bytes=").removeSuffix("-").toLong()
                            check(offset in 1 until size)
                            response("HTTP/1.1 206 Partial Content\r\nConnection: close\r\nContent-Length: " +
                                (size - offset) + "\r\nContent-Range: bytes " + offset + "-" + (size - 1) + "/" +
                                size + "\r\n\r\n", offset, size)
                        }
                    }
                }
            } catch (problem: Throwable) {
                if (!server.isClosed) failure.set(problem)
            }
        }
        try {
            val url = URI("https://127.0.0.1:" + server.localPort + "/Luna.apk")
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
            serving.join(5_000)
            failure.get()?.let { throw AssertionError("Fixture server failed", it) }
            assertFalse(serving.isAlive)
        } finally {
            server.close()
            serving.join(2_000)
        }
    }
}
