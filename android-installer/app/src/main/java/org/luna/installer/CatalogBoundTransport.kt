package org.luna.installer

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import java.net.URI
import javax.net.ssl.HttpsURLConnection

/** Isolated v4 test adapter. Binding to a verified Android Network avoids implicit cellular fallback. */
internal class CatalogBoundTransport(context: Context, initial: URI, size: Long) {
    private val manager = context.getSystemService(ConnectivityManager::class.java)
        ?: throw CatalogRangePolicy.Metered()
    private val network: Network = manager.activeNetwork ?: throw CatalogRangePolicy.Metered()

    private fun allowed(): Boolean {
        if (manager.activeNetwork != network || manager.isActiveNetworkMetered) return false
        val caps = manager.getNetworkCapabilities(network) ?: return false
        return caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) &&
            caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
    }

    private val transfer = CatalogHttpsTransport(initial, size, ::allowed,
        { uri -> network.openConnection(uri.toURL()) as HttpsURLConnection })

    fun resume(offset: Long): CatalogResume.Source = transfer.resume(offset)
}
