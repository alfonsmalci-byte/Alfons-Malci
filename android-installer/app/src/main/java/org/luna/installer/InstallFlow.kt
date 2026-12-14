package org.luna.installer

import android.app.ActivityOptions
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import java.util.UUID

internal object InstallFlow {
    private const val RESULT = "org.luna.installer.RESULT"
    private const val SID = "expected_session"
    private const val TOKEN = "install_token"
    private const val VALIDITY = 30 * 60_000L

    @Synchronized
    fun commit(ctx: Context, stage: ReleaseFiles.Staged, onCopy: (Long, Long) -> Unit = { _, _ -> }): Int {
        if (!ctx.packageManager.canRequestPackageInstalls()) reject("Autoriza esta fuente en los ajustes de Android.")
        val history = History(ctx)
        if (history.active().isNotEmpty()) reject("Hay una instalación pendiente.")
        ReleaseFiles.recheck(ctx, stage)
        val pkg = stage.release.pkg
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply {
            setAppPackageName(pkg)
            setSize(stage.release.size)
            if (Build.VERSION.SDK_INT >= 31) setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_REQUIRED)
        }
        val installer = ctx.packageManager.packageInstaller
        val id = installer.createSession(params)
        val token = UUID.randomUUID().toString()
        val updating = ReleaseFiles.installed(ctx, pkg) != null
        var record: Long? = null
        try {
            record = history.add(pkg, stage.release.code, stage.release.version, stage.source,
                "Instalando", "Esperando a Android.", id, token, stage.trust.cert, updating)
            val intent = Intent(ctx, InstallResultReceiver::class.java).setAction(RESULT)
                .setData(Uri.parse("luna-installer://result/" + token)).putExtra(SID, id).putExtra(TOKEN, token)
            val callback = PendingIntent.getBroadcast(ctx, id, intent, PendingIntent.FLAG_MUTABLE)
            installer.openSession(id).use { s ->
                s.openWrite("base.apk", 0, stage.release.size).use { out ->
                    val size = stage.release.size
                    var copied = 0L
                    val buffer = ByteArray(64 * 1024)
                    onCopy(0L, size)
                    stage.apk.inputStream().use { input ->
                        while (true) {
                            val count = input.read(buffer)
                            if (count < 0) break
                            if (count == 0) continue
                            copied += count
                            if (copied > size) reject("El archivo temporal cambió.")
                            out.write(buffer, 0, count)
                            onCopy(copied, size)
                        }
                    }
                    if (copied != size) reject("El archivo temporal cambió.")
                    s.fsync(out)
                }
                s.commit(callback.intentSender)
            }
            return id
        } catch (e: Exception) {
            runCatching { installer.abandonSession(id) }
            record?.let { history.update(it, "Error de instalación", "Android no pudo iniciar la sesión.") }
            throw e
        }
    }

    private fun pending(ctx: Context, entry: Entry, intent: Intent? = null): PendingIntent? {
        // The confirmation Intent is supplied by Android to our private callback.
        // Match a dummy copy by its retained full key by using a single-Activity
        // wrapper (below), instead of attempting to serialize the OS Intent.
        val key = Uri.parse("luna-installer://confirm/" + entry.token)
        val wrapper = Intent(ctx, ConfirmActivity::class.java).setData(key).putExtra(SID, entry.session)
        if (intent != null) wrapper.putExtra(Intent.EXTRA_INTENT, intent)
        return PendingIntent.getActivity(ctx, entry.session, wrapper,
            PendingIntent.FLAG_IMMUTABLE or (if (intent != null) PendingIntent.FLAG_UPDATE_CURRENT else PendingIntent.FLAG_NO_CREATE))
    }
    fun handle(ctx: Context, result: Intent) {
        if (result.action != RESULT) return
        val id = result.getIntExtra(SID, -1)
        if (id < 0 || result.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1) != id) return
        val token = result.getStringExtra(TOKEN) ?: return
        if (result.data?.lastPathSegment != token) return
        val history = History(ctx)
        val entry = history.find(id, token) ?: return
        if (entry.status !in listOf("Instalando", "Confirmación pendiente")) return
        when (val status = result.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                @Suppress("DEPRECATION")
                val ui = if (Build.VERSION.SDK_INT >= 33) result.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                    else result.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
                if (ui == null) {
                    history.update(entry.id, "Error de instalación", "Android no envió la confirmación.")
                    runCatching { ctx.packageManager.packageInstaller.abandonSession(id) }
                    return
                }
                pending(ctx, entry, ui)
                history.update(entry.id, "Confirmación pendiente", "Confirma o cancela en el instalador de Android.")
                if (MainActivity.visible?.get()?.showConfirmation(entry) != true) {
                    Notices.send(ctx, id, "Confirma la instalación", "Abre LUNA Installer para continuar con Android.")
                }
            }
            PackageInstaller.STATUS_SUCCESS -> {
                if (!finalizeSuccess(ctx, history, entry)) {
                    history.update(entry.id, "Error de instalación", "Android informó éxito, pero la versión o firma final no coincide.")
                    Notices.send(ctx, id, "No se verificó la instalación", "Consulta el historial.")
                }
            }
            else -> {
                pending(ctx, entry)?.cancel()
                val cancelled = status == PackageInstaller.STATUS_FAILURE_ABORTED
                val state = if (cancelled) "Cancelado" else "Error de instalación"
                val detail = when (status) {
                    PackageInstaller.STATUS_FAILURE_ABORTED -> "La sesión fue cancelada por el usuario o por Android."
                    PackageInstaller.STATUS_FAILURE_BLOCKED -> "Android bloqueó esta instalación."
                    PackageInstaller.STATUS_FAILURE_CONFLICT -> "La firma o el paquete entra en conflicto con una app instalada."
                    PackageInstaller.STATUS_FAILURE_INCOMPATIBLE -> "El APK no es compatible con este dispositivo."
                    PackageInstaller.STATUS_FAILURE_INVALID -> "Android rechazó el contenido o la firma del APK."
                    PackageInstaller.STATUS_FAILURE_STORAGE -> "No hay espacio suficiente para instalar."
                    else -> "Android no completó la sesión (código " + status + ")."
                }
                history.update(entry.id, state, detail)
                Notices.send(ctx, id, state, detail)
            }
        }
    }
    fun show(ctx: Context, entry: Entry): Boolean {
        val action = pending(ctx, entry) ?: return false
        return runCatching {
            val options = ActivityOptions.makeBasic()
            if (Build.VERSION.SDK_INT >= 34) options.setPendingIntentBackgroundActivityStartMode(
                ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED)
            action.send(ctx, 0, null, null, null, null, options.toBundle())
            true
        }.getOrDefault(false)
    }

    fun reconcile(ctx: Context) {
        val history = History(ctx)
        val installer = ctx.packageManager.packageInstaller
        for (entry in history.active()) {
            if (finalizeSuccess(ctx, history, entry)) continue
            if (System.currentTimeMillis() - entry.time > VALIDITY || installer.getSessionInfo(entry.session) == null) {
                val timedOut = System.currentTimeMillis() - entry.time > VALIDITY
                if (timedOut) runCatching { installer.abandonSession(entry.session) }
                pending(ctx, entry)?.cancel()
                history.update(entry.id, "No confirmado", "La sesión ya no está disponible. Puedes iniciar otro intento.")
            }
        }
    }
    /** Both Android's callback and foreground recovery can observe the same result. */
    private fun finalizeSuccess(ctx: Context, history: History, entry: Entry): Boolean {
        if (!present(ctx, entry)) return false
        val state = if (entry.update) "Actualizado" else "Instalado"
        if (history.finalizeActive(entry.id, state, "Versión y firma comprobadas después de instalar.")) {
            pending(ctx, entry)?.cancel()
            Notices.send(ctx, entry.session, "Instalación finalizada", state + " · " + entry.version)
            if (entry.pkg == LUNA_PACKAGE)
                runCatching { CatalogRetry.clean(ctx.cacheDir, System.currentTimeMillis(), entry.code) }
        }
        // A second observer must not re-notify for the same completed session.
        return true
    }

    private fun present(ctx: Context, entry: Entry): Boolean = ReleaseFiles.installed(ctx, entry.pkg)?.let {
        it.longVersionCode == entry.code && ReleaseFiles.cert(it) == entry.signer
    } == true
}

class InstallResultReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        try {
            if (intent.action == Intent.ACTION_MY_PACKAGE_REPLACED) InstallFlow.reconcile(context)
            else InstallFlow.handle(context, intent)
        }
        catch (_: android.database.sqlite.SQLiteException) {
            Notices.send(context, Int.MAX_VALUE - 49, "Historial no disponible", "No se pudo registrar la sesión. No se borró el historial.")
        }
    }
}

class ConfirmActivity : android.app.Activity() {
    override fun onCreate(state: android.os.Bundle?) {
        super.onCreate(state)
        if (state == null) {
            @Suppress("DEPRECATION")
            val ui = if (Build.VERSION.SDK_INT >= 33) intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                else intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
            if (ui != null) runCatching { startActivity(ui) }
        }
        finish()
    }
}
