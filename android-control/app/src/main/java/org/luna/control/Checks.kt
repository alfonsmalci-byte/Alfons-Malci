package org.luna.control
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
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

internal object Checks {
    val githubSources = listOf(ISSUE,COMMENTS,RUNS,RELEASES)
    private val pending = Mutex()
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("control_config",Context.MODE_PRIVATE)
    fun cadence(ctx: Context) = prefs(ctx).getInt("cadence_hours",0)
    fun notices(ctx: Context) = prefs(ctx).getBoolean("notices_enabled",true)
    fun setNotices(ctx: Context, enabled: Boolean) { prefs(ctx).edit().putBoolean("notices_enabled",enabled).apply() }
    fun permission(ctx: Context) = Build.VERSION.SDK_INT < 33 ||
        ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
    fun schedule(ctx: Context, hours: Int) {
        require(hours in setOf(0,24,168))
        prefs(ctx).edit().putInt("cadence_hours",hours).apply()
        val manager = WorkManager.getInstance(ctx)
        if (hours == 0) manager.cancelUniqueWork("luna-control-periodic")
        else manager.enqueueUniquePeriodicWork("luna-control-periodic", ExistingPeriodicWorkPolicy.UPDATE,
            PeriodicWorkRequestBuilder<ControlWorker>(hours.toLong(),TimeUnit.HOURS)
                .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).build())
                .setInitialDelay(15,TimeUnit.MINUTES).build())
    }
    private fun notice(ctx: Context, id: Int, title: String, text: String) {
        if (!notices(ctx) || !permission(ctx)) return
        val mgr = ctx.getSystemService(NotificationManager::class.java) ?: return
        val channel = "luna_control"
        mgr.createNotificationChannel(NotificationChannel(channel,"Avisos de LUNA Control",NotificationManager.IMPORTANCE_DEFAULT))
        val intent = Intent(ctx, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val tap = PendingIntent.getActivity(ctx,0,intent,PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val n = Notification.Builder(ctx,channel).setSmallIcon(R.drawable.ic_luna_control).setContentTitle(title)
            .setContentText(text).setContentIntent(tap).setVisibility(Notification.VISIBILITY_PRIVATE).setAutoCancel(true).build()
        runCatching { mgr.notify(id,n) }
    }
    suspend fun refresh(ctx: Context, sources: List<String>, automated: Boolean = false): Pair<Int, Int> =
        pending.withLock {
            withContext(Dispatchers.IO) {
                val store = Store(ctx)
                var ok = 0
                var errors = 0
                for (source in sources) {
                    if (automated && cadence(ctx) == 0) break
                    val prior = store.states().firstOrNull { it.name == source }
                    try {
                        val evidence = if (source == HISTORY) InstallerSource.read(ctx) else PublicSource.fetch(source)
                        val new = store.save(source,evidence)
                        ok++
                        val relevant = new.filter { it.kind in setOf("error","release","notification","update") }
                        if (relevant.isNotEmpty())
                            notice(ctx,source.hashCode(),"Novedades de Luna",relevant.size.toString() + " registros nuevos de " + source)
                    } catch (e: CancellationException) { throw e }
                    catch (e: Exception) {
                        errors++
                        val detail = (e as? SourceProblem)?.message ?: if (source == HISTORY)
                            "No se pudo leer el historial; se conservó la copia anterior."
                        else "La consulta no se pudo completar; se conservó la copia anterior."
                        val changed = store.fail(source,detail)
                        if (changed && automated && (prior?.success ?: 0L) > 0L)
                            notice(ctx,source.hashCode(),"No se pudo consultar",source + ". Se conservó la última evidencia.")
                    }
                }
                ok to errors
            }
        }
}
class ControlWorker(ctx: Context, args: WorkerParameters): CoroutineWorker(ctx,args) {
    override suspend fun doWork(): Result {
        if (Checks.cadence(applicationContext) == 0) return Result.success()
        return try {
            Checks.refresh(applicationContext,Checks.githubSources + HISTORY,true)
            Result.success()
        } catch (e: CancellationException) { throw e } catch (_: Exception) { Result.failure() }
    }
}
