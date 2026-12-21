package com.ardia.android.proof

import android.os.Build
import android.util.Log
import com.ardia.browser.SystemTrust
import java.net.URL
import java.util.concurrent.TimeUnit
import okhttp3.ConnectionPool
import okhttp3.Request
import org.junit.Assert.assertEquals
import org.junit.Test

class TrustStoreChange {
    @Test
    fun clientsAlreadyBuiltFollowTheStore() {
        val client = SystemTrust.client().connectionPool(ConnectionPool(0, 1, TimeUnit.MILLISECONDS)).build()
        val address = "https://www.google.com/generate_204"
        val fetches = mapOf<String, () -> Int>(
            "OkHttp" to { client.newCall(Request.Builder().url(address).header("Connection", "close").build()).execute().use { it.code } },
            "HttpURLConnection" to { SystemTrust.open(URL(address)).run { setRequestProperty("Connection", "close"); responseCode.also { disconnect() } } },
        )
        val seen = fetches.mapValues { mutableListOf<String>() }
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(50)
        while (System.nanoTime() < until) {
            for ((name, fetch) in fetches) {
                val outcome = runCatching { "accepted ${fetch()}" }.getOrElse { "refused ${it.javaClass.simpleName}" }
                if (seen.getValue(name).lastOrNull() != outcome) {
                    seen.getValue(name) += outcome
                    Log.i("TRUSTPROOF", "api ${Build.VERSION.SDK_INT} store: $name $outcome")
                }
            }
            Thread.sleep(700)
        }
        for ((name, outcomes) in seen) assertEquals(name, listOf("accepted 204", "refused SSLHandshakeException", "accepted 204"), outcomes)
    }
}
