package org.luna.installer

import android.Manifest
import android.content.Intent
import android.database.sqlite.SQLiteException
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.lang.ref.WeakReference
import java.text.DateFormat
import java.util.Date
import java.util.concurrent.atomic.AtomicBoolean

class MainActivity : ComponentActivity() {
    internal companion object {
        var visible: WeakReference<MainActivity>? = null
        private val downloading = AtomicBoolean(false)
        private const val STORAGE_ERROR = "Historial local no disponible. El archivo no se borró. No se iniciará otra instalación."
    }
    private var busy by mutableStateOf(false)
    private var message by mutableStateOf("")
    private var stage by mutableStateOf<ReleaseFiles.Staged?>(null)
    private data class Offer(val entry: CatalogEntry, val available: Boolean, val blocked: String?)
    private data class Progress(val label: String, val copied: Long = 0, val total: Long = 0)
    private var catalog by mutableStateOf<List<Offer>?>(null)
    private val progress = MutableStateFlow<Progress?>(null)
    private var mayInstall by mutableStateOf(false)
    private var canNotify by mutableStateOf(false)
    private var automatic by mutableStateOf(false)
    private var triedSession = -1
    private val openBundle = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) stage("Archivo con manifiesto") { ReleaseFiles.importBundle(this, uri) }
    }
    private val openApk = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) stage("APK local") { ReleaseFiles.importApk(this, uri) }
    }
    private val openInstaller = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) stage("APK local de Installer") { TrustedCatalog.importInstallerApk(this, uri) }
    }
    private val notificationPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        canNotify = allowed
        message = if (allowed) "Notificaciones autorizadas." else "Android no concedió las notificaciones."
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        enableEdgeToEdge()
        ReleaseFiles.cleanStale(this)
        if (!downloading.get()) runCatching { History(this).interruptDownloads() }
        setup()
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                primary = Color(0xFFA3F0CD), onPrimary = Color(0xFF073429),
                background = Color(0xFF101A17), surface = Color(0xFF182420),
                surfaceVariant = Color(0xFF263B34), secondary = Color(0xFFAFCBC0))) {
                Screen()
            }
        }
    }
    override fun onResume() {
        super.onResume()
        visible = WeakReference(this)
        setup()
        try { InstallFlow.reconcile(this) } catch (_: SQLiteException) { message = STORAGE_ERROR }
        lifecycleScope.launch(Dispatchers.IO) {
            runCatching { CatalogRetry.clean(this@MainActivity.cacheDir, System.currentTimeMillis()) }
        }
    }
    override fun onPause() {
        if (visible?.get() === this) visible = null
        super.onPause()
    }
    override fun onDestroy() {
        stage?.delete()
        super.onDestroy()
    }
    private fun setup() {
        mayInstall = packageManager.canRequestPackageInstalls()
        canNotify = Notices.permitted(this)
        automatic = UpdateSchedule.enabled(this)
    }
    internal fun showConfirmation(entry: Entry, manual: Boolean = false): Boolean {
        if (isFinishing || visible?.get() !== this || (!manual && triedSession == entry.session)) return false
        if (!InstallFlow.show(this, entry)) return false
        triedSession = entry.session
        return true
    }
    private fun short(e: Exception): String = when (e) {
        is ReleaseRejected -> e.message.orEmpty()
        is SQLiteException -> STORAGE_ERROR
        else -> "No se pudo leer o comprobar el archivo. Vuelve a seleccionarlo."
    }
    private fun stage(source: String, load: () -> ReleaseFiles.Staged) {
        if (busy) return
        stage?.delete()
        stage = null
        message = "Verificando el archivo…"
        progress.value = Progress("Verificando firma y versión")
        busy = true
        lifecycleScope.launch {
            try {
                stage = withContext(Dispatchers.IO) { load() }
                message = "Versión verificada. Android te pedirá confirmación antes de instalar."
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val why = short(e)
                val saved = runCatching { History(this@MainActivity).add(source = source,
                    status = "Paquete rechazado", details = why) }.isSuccess
                message = if (saved) "Paquete rechazado: " + why else STORAGE_ERROR
            } finally { progress.value = null; busy = false }
        }
    }
    private fun authorize() {
        runCatching { startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + packageName))) }
            .onFailure { message = "No se pudieron abrir los ajustes de esta fuente." }
    }
    private fun begin() {
        if (busy) return
        val candidate = stage ?: return
        if (!packageManager.canRequestPackageInstalls()) {
            authorize()
            return
        }
        busy = true
        lifecycleScope.launch {
            try { commit(candidate) }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { message = "No se inició la instalación: " + short(e) }
            finally { progress.value = null; busy = false }
        }
    }

    private suspend fun commit(candidate: ReleaseFiles.Staged) {
        message = "Preparando la confirmación de Android…"
        progress.value = Progress("Verificando el APK antes de instalar")
        withContext(Dispatchers.IO) {
            InstallFlow.commit(this@MainActivity, candidate) { bytes, total ->
                progress.value = Progress("Copiando a Android", bytes, total)
            }
        }
        candidate.delete()
        stage = null
        message = "Sigue la confirmación de Android. Consulta el resultado en Historial."
    }

    private fun checkOfficial() {
        if (busy) return
        busy = true
        catalog = null
        message = "Consultando el catálogo oficial…"
        progress.value = Progress("Consultando y comprobando la firma del catálogo")
        lifecycleScope.launch {
            try {
                val offers = withContext(Dispatchers.IO) {
                    val entries = TrustedCatalog.fetch()
                    val rows = entries.map { entry ->
                        try { Offer(entry, TrustedCatalog.available(this@MainActivity, entry), null) }
                        catch (e: ReleaseRejected) { Offer(entry, false, e.message.orEmpty()) }
                    }
                    History(this@MainActivity).add(source = "Consulta manual", status = "Catálogo comprobado",
                        details = rows.size.toString() + " paquetes autorizados. No se descargó ningún APK.")
                    rows
                }
                catalog = offers
                message = if (offers.isEmpty()) "El catálogo verificado no ofrece aplicaciones."
                    else "Catálogo verificado. Elige un paquete para iniciar su descarga."
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val why = (e as? ReleaseRejected)?.message ?: if (e is SQLiteException) STORAGE_ERROR else "No se pudo consultar la red."
                val persisted = withContext(Dispatchers.IO) { runCatching { History(this@MainActivity).add(
                    source = "Consulta manual", status = "Sin catálogo verificado", details = why) }.isSuccess }
                message = if (persisted) why else STORAGE_ERROR
            } finally { progress.value = null; busy = false }
        }
    }

    private fun select(entry: CatalogEntry) {
        if (busy || !downloading.compareAndSet(false, true)) return
        stage?.delete()
        stage = null
        busy = true
        message = "Descargando " + entry.title + "…"
        progress.value = Progress("Descargando APK", 0, entry.release.size)
        lifecycleScope.launch {
            val history = History(this@MainActivity)
            var record: Long? = null
            var candidate: ReleaseFiles.Staged? = null
            try {
                val prepared = withContext(Dispatchers.IO) {
                    record = history.add(entry.release.pkg, entry.release.code, entry.release.version,
                        "Catálogo oficial", "Descargando", "Descarga iniciada por elección explícita.")
                    val progressCallback: (Long, Long) -> Unit = { bytes, total ->
                        progress.value = Progress(if (bytes < total) "Descargando APK" else "Comprobando SHA-256 y firma", bytes, total)
                    }
                    TrustedCatalog.prepare(this@MainActivity, entry, progressCallback).also { candidate = it }
                }
                withContext(Dispatchers.IO) { record?.let {
                    history.update(it, "Descargado y verificado", "SHA-256, certificado y versión comprobados.")
                } }
                stage = prepared
                if (packageManager.canRequestPackageInstalls()) commit(prepared)
                else message = "APK verificado. Habilita esta fuente en Android para continuar."
            } catch (e: CancellationException) {
                record?.let { runCatching { history.update(it, "Descarga interrumpida", "Vuelve a elegir el paquete en el catálogo.") } }
                candidate?.delete()
                throw e
            } catch (_: CatalogRangePolicy.Metered) {
                // Keep the private partial. It is not a rejected package and is rechecked on retry.
                record?.let { runCatching { history.update(it, CatalogRangePolicy.PAUSED, CatalogRangePolicy.PAUSED_HELP) } }
                message = CatalogRangePolicy.PAUSED + ". " + CatalogRangePolicy.PAUSED_HELP
            } catch (e: Exception) {
                val why = short(e)
                if (stage == null) {
                    candidate?.delete()
                    record?.let { runCatching { history.update(it, "Descarga rechazada", why) } }
                    message = "Descarga rechazada: " + why
                } else {
                    record?.let { runCatching { history.update(it, "Instalación no iniciada", why) } }
                    message = "No se inició la instalación: " + why
                }
            } finally { progress.value = null; busy = false; downloading.set(false) }
        }
    }

    @OptIn(ExperimentalLayoutApi::class)
    @Composable private fun Screen() {
        var section by rememberSaveable { mutableStateOf("Inicio") }
        val tick by History.changed.collectAsState()
        val progressNow by progress.collectAsState()
        val loaded = remember(tick) { runCatching { History(this).all() } }
        val h = loaded.getOrDefault(emptyList())
        val pending = h.firstOrNull { it.status == "Confirmación pendiente" }
        val transferring = h.any { it.status == "Instalando" }
        val query = h.firstOrNull { it.source == "Consulta manual" }
        val allowWork = !busy && loaded.isSuccess && pending == null && !transferring
        Scaffold { pad ->
            LazyColumn(Modifier.fillMaxSize().padding(pad).padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)) {
                item {
                    Column(Modifier.padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text("LUNA Installer", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
                        Text("Instalación segura para Luna", style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.secondary)
                    }
                }
                item {
                    FlowRow(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        listOf("Inicio", "Catálogo", "Instalaciones", "Actualizaciones",
                            "Notificaciones", "Historial", "Configuración").forEach { label ->
                            FilterChip(selected = section == label, onClick = { section = label },
                                label = { Text(label, softWrap = false, style = MaterialTheme.typography.labelMedium) })
                        }
                    }
                }
                if (loaded.isFailure || message.isNotBlank()) item {
                    Surface(color = MaterialTheme.colorScheme.surfaceVariant, shape = MaterialTheme.shapes.medium) {
                        Text(if (loaded.isFailure) STORAGE_ERROR else message, Modifier.fillMaxWidth().padding(10.dp),
                            style = MaterialTheme.typography.bodyMedium)
                    }
                }
                progressNow?.let { current -> item { ProgressPanel(current) } }
                if (pending != null) item {
                    Column {
                        Text("Esperando tu confirmación en Android.")
                        OutlinedButton(onClick = { if (!showConfirmation(pending, true))
                            message = "La confirmación ya no está disponible." }) { Text("Abrir confirmación") }
                    }
                } else if (transferring && progressNow == null) item {
                    ProgressPanel(Progress("Android está procesando la instalación"))
                }
                when (section) {
                    "Inicio" -> item {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Panel("Tu instalador independiente",
                                "No modifica Luna por sí solo ni necesita Termux, Telegram o Chrome. Las instalaciones se confirman en Android.")
                            val installed = ReleaseFiles.installed(this@MainActivity, LUNA_PACKAGE)
                            Panel("Luna Autónoma", when {
                                installed == null -> "No está instalada en este dispositivo."
                                ReleaseFiles.cert(installed) != LUNA_CERT -> "Instalada con un certificado distinto; no se actualizará."
                                else -> "Versión instalada: " + installed.versionName.orEmpty() + ". Certificado reconocido."
                            })
                            Panel("Installer " + BuildConfig.VERSION_NAME, "Consulta publicaciones en Catálogo o elige un APK local autenticado.")
                            Button(onClick = { section = "Catálogo" }) { Text("Abrir catálogo") }
                            OutlinedButton(onClick = { section = "Instalaciones" }) { Text("Abrir instalaciones") }
                        }
                    }
                    "Instalaciones" -> item {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Panel("Instalaciones", "Elige un ZIP oficial autenticado o un APK local firmado con el certificado conocido de Luna.")
                            Button(onClick = { openBundle.launch(arrayOf("*/*")) }, enabled = allowWork) {
                                Text("Abrir paquete verificado")
                            }
                            OutlinedButton(onClick = { openApk.launch(arrayOf("*/*")) }, enabled = allowWork) {
                                Text("Abrir APK de Luna")
                            }
                            Candidate(allowWork)
                        }
                    }
                    "Catálogo", "Actualizaciones" -> {
                        val onlyUpdates = section == "Actualizaciones"
                        item {
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Panel(if (onlyUpdates) "Aplicaciones instaladas" else "Catálogo oficial",
                                    "Solo aparecen paquetes de Luna con un catálogo firmado. Al elegir uno se descarga el APK; Android siempre pide confirmación.")
                                Button(onClick = { checkOfficial() }, enabled = allowWork) {
                                    Text(if (onlyUpdates) "Buscar actualización" else "Consultar catálogo")
                                }
                                if (query != null) Panel("Última consulta · " + query.status,
                                    DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(query.time)) +
                                        "\n" + query.details)
                                if (onlyUpdates) {
                                    OutlinedButton(onClick = { openInstaller.launch(arrayOf("*/*")) }, enabled = allowWork) {
                                        Text("Abrir APK de Installer")
                                    }
                                    Text("Actualización manual de Installer: el APK debe conservar su certificado y ser más nuevo.")
                                }
                                Candidate(allowWork)
                            }
                        }
                        val offers = catalog
                        if (offers != null) {
                            val rows = if (onlyUpdates) offers.filter {
                                ReleaseFiles.installed(this@MainActivity, it.entry.release.pkg) != null
                            } else offers
                            if (rows.isEmpty()) item {
                                Text(if (onlyUpdates) "El catálogo verificado no ofrece actualizaciones para estas apps."
                                    else "El catálogo verificado no contiene ningún paquete.")
                            }
                            items(rows, key = { it.entry.id }) { row -> OfferCard(row, allowWork) }
                        }
                    }
                    "Notificaciones" -> item {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Panel("Notificaciones", if (canNotify)
                                "Android permite avisos de resultados y publicaciones verificadas."
                            else "Los resultados siguen en Historial aunque los avisos estén desactivados.")
                            if (!canNotify && Build.VERSION.SDK_INT >= 33)
                                Button(onClick = { notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS) }) {
                                    Text("Permitir notificaciones")
                                }
                            OutlinedButton(onClick = {
                                startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName))
                            }) { Text("Ajustes de notificaciones") }
                        }
                    }
                    "Configuración" -> item {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Panel("Revisión periódica", if (automatic)
                                "Activada. Cada día, en redes no medidas. No instala ni descarga el APK."
                            else "Desactivada. No se realizan consultas programadas.")
                            OutlinedButton(onClick = {
                                UpdateSchedule.set(this@MainActivity, !automatic)
                                automatic = UpdateSchedule.enabled(this@MainActivity)
                            }, enabled = ReleaseFiles.production.key.isNotBlank()) {
                                Text(if (automatic) "Desactivar consultas" else "Activar consultas diarias")
                            }
                            Panel("Permiso de instalación", if (mayInstall)
                                "Android permite solicitar instalaciones desde esta app; seguirá pidiendo confirmación."
                            else "Android aún no permite solicitar instalaciones desde LUNA Installer.")
                            if (!mayInstall) OutlinedButton(onClick = ::authorize) { Text("Permitir instalación en Android") }
                        }
                    }
                    "Historial" -> {
                        item {
                            Text("Historial de instalaciones y consultas", style = MaterialTheme.typography.titleLarge)
                            if (loaded.isSuccess && h.isEmpty()) Text("Todavía no hay resultados guardados.")
                        }
                        items(h, key = { it.id }) { row -> EntryCard(row) }
                    }
                }
                item { Column(Modifier.padding(bottom = 16.dp)) {} }
            }
        }
    }

    @Composable private fun OfferCard(offer: Offer, allowed: Boolean) {
        Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFF1E3029))) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(offer.entry.title, style = MaterialTheme.typography.titleLarge)
                Text("Versión " + offer.entry.release.version + " · " +
                    android.text.format.Formatter.formatFileSize(this@MainActivity, offer.entry.release.size))
                if (offer.available) Button(onClick = { select(offer.entry) }, enabled = allowed) {
                    Text("Descargar e instalar")
                } else Text(offer.blocked ?: "Ya tienes esa versión o una posterior.")
            }
        }
    }

    @Composable private fun ProgressPanel(task: Progress) {
        Column(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(task.label, style = MaterialTheme.typography.bodyMedium)
            if (task.total > 0) {
                val ratio = (task.copied.toDouble() / task.total).toFloat().coerceIn(0f, 1f)
                Text(task.copied.toString() + " / " + task.total + " bytes")
                LinearProgressIndicator(progress = { ratio }, modifier = Modifier.fillMaxWidth())
            } else LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
        }
    }

    @Composable private fun Candidate(allowed: Boolean) {
        stage?.let {
            val name = if (it.release.pkg == INSTALLER_PACKAGE) "Installer" else "Luna"
            Panel(name + " · " + it.release.version, it.source + "\n" +
                if (it.source.startsWith("APK local"))
                    "Certificado y versión verificados. No se cotejó un manifiesto de publicación."
                else "Manifiesto, SHA-256, certificado y versión verificados.")
            if (!mayInstall) {
                OutlinedButton(onClick = ::authorize) { Text("Permitir instalación en Android") }
            }
            Button(onClick = ::begin, enabled = allowed) { Text("Instalar con Android") }
        }
    }
    @Composable private fun EntryCard(row: Entry) {
        Panel(row.status + if (row.version.isBlank()) "" else " · " + row.version,
            DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(row.time)) + " · " +
                row.source + "\n" + row.details)
    }
    @Composable private fun Panel(title: String, body: String) {
        Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFF1E3029))) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                Text(body, style = MaterialTheme.typography.bodyMedium)
            }
        }
    }
}
