package org.luna.installer

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.IOException
import java.util.concurrent.TimeUnit

internal object Notices {
    const val CHANNEL = "luna_install"
    fun permitted(ctx: Context) = Build.VERSION.SDK_INT < 33 ||
        ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
    fun send(ctx: Context, id: Int, title: String, body: String) {
        if (!permitted(ctx)) return
        val nm = ctx.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(CHANNEL, "Instalaciones y actualizaciones", NotificationManager.IMPORTANCE_DEFAULT))
        val launch = Intent(ctx, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val tap = PendingIntent.getActivity(ctx, 0, launch, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val notification = Notification.Builder(ctx, CHANNEL).setSmallIcon(R.drawable.ic_luna)
            .setContentTitle(title).setContentText(body).setStyle(Notification.BigTextStyle().bigText(body))
            .setVisibility(Notification.VISIBILITY_PRIVATE).setContentIntent(tap).setAutoCancel(true).build()
        runCatching { nm.notify(id, notification) }
    }
}

internal object UpdateSchedule {
    private const val NAME = "luna-installer-catalog"
    private const val SETTING = "periodic_checks"
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("installer_settings", Context.MODE_PRIVATE)
    fun enabled(ctx: Context) = prefs(ctx).getBoolean(SETTING, false) && ReleaseFiles.production.key.isNotBlank()
    fun set(ctx: Context, enable: Boolean) {
        val enabled = enable && ReleaseFiles.production.key.isNotBlank()
        prefs(ctx).edit().putBoolean(SETTING, enabled).apply()
        val manager = WorkManager.getInstance(ctx)
        if (!enabled) { manager.cancelUniqueWork(NAME); return }
        val rules = Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).build()
        val request = PeriodicWorkRequestBuilder<CatalogWorker>(24, TimeUnit.HOURS)
            .setConstraints(rules).setInitialDelay(15, TimeUnit.MINUTES).build()
        manager.enqueueUniquePeriodicWork(NAME, ExistingPeriodicWorkPolicy.KEEP, request)
    }
}

class CatalogWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        val ctx = applicationContext
        if (!UpdateSchedule.enabled(ctx)) return@withContext Result.success()
        val h = History(ctx)
        try {
            val available = ReleaseFiles.remoteManifest()
            val old = ReleaseFiles.installed(ctx, available.pkg)
            if (old != null && ReleaseFiles.cert(old) != LUNA_CERT) {
                h.add(source = "Canal oficial", status = "Firma incompatible",
                    details = "La versión instalada no usa el certificado autorizado. No se modificó.")
                return@withContext Result.success()
            }
            if (available.code > (old?.longVersionCode ?: 0L) && !h.notified(available.code) &&
                available.code >= h.highestSuccessful(available.pkg) && UpdateSchedule.enabled(ctx)) {
                h.add(available.pkg, available.code, available.version, "Canal oficial", "Actualización disponible",
                    "Manifiesto autenticado. No se descargó ni instaló el APK.")
                Notices.send(ctx, Int.MAX_VALUE - 50, "Versión de Luna disponible", "Versión " + available.version)
            }
            Result.success()
        } catch (e: ReleaseRejected) {
            h.add(source = "Canal oficial", status = "Sin publicación verificada", details = e.message.orEmpty())
            Result.success()
        } catch (_: IOException) {
            if (runAttemptCount < 2) Result.retry() else {
                h.add(source = "Canal oficial", status = "Error de red", details = "No se pudo consultar la publicación después de 3 intentos.")
                Result.success()
            }
        }
    }
}
