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
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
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
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.lang.ref.WeakReference
import java.text.DateFormat
import java.util.Date

class MainActivity : ComponentActivity() {
    internal companion object {
        var visible: WeakReference<MainActivity>? = null
        private const val STORAGE_ERROR = "Historial local no disponible. El archivo no se borró. No se iniciará otra instalación."
    }
    private var busy by mutableStateOf(false)
    private var message by mutableStateOf("")
    private var stage by mutableStateOf<ReleaseFiles.Staged?>(null)
    private var catalog by mutableStateOf<Release?>(null)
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
    private val notificationPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        canNotify = allowed
        message = if (allowed) "Notificaciones autorizadas." else "Android no concedió las notificaciones."
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        enableEdgeToEdge()
        ReleaseFiles.cleanStale(this)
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
            } finally { busy = false }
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
        message = "Preparando la confirmación de Android…"
        busy = true
        lifecycleScope.launch {
            try {
                withContext(Dispatchers.IO) { InstallFlow.commit(this@MainActivity, candidate) }
                candidate.delete()
                stage = null
                message = "Sigue la confirmación de Android. Consulta el resultado en Historial."
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { message = "No se inició la instalación: " + short(e) }
            finally { busy = false }
        }
    }
    private fun checkOfficial() {
        if (busy) return
        busy = true
        catalog = null
        message = "Consultando el canal oficial…"
        lifecycleScope.launch {
            try {
                val info = withContext(Dispatchers.IO) { ReleaseFiles.remoteManifest().also {
                    ReleaseFiles.checkVersion(this@MainActivity, it, ReleaseFiles.production)
                } }
                catalog = info
                message = "Versión " + info.version + " disponible. No se descargó el APK."
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val why = (e as? ReleaseRejected)?.message ?: "No se pudo consultar la red."
                message = why
            } finally { busy = false }
        }
    }

    @Composable private fun Screen() {
        var section by rememberSaveable { mutableStateOf("Inicio") }
        val tick by History.changed.collectAsState()
        val loaded = remember(tick) { runCatching { History(this).all() } }
        val h = loaded.getOrDefault(emptyList())
        val active = h.firstOrNull { it.status == "Confirmación pendiente" }
        Scaffold { pad ->
            Column(Modifier.fillMaxSize().padding(pad).padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Column(Modifier.padding(top = 12.dp)) {
                    Text("LUNA Installer", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
                    Text("Instalación segura para Luna", style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.secondary)
                }
                listOf(listOf("Inicio", "Instalaciones", "Actualizaciones"),
                    listOf("Notificaciones", "Historial", "Configuración")).forEach { group ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        group.forEach { label ->
                            FilterChip(selected = section == label, onClick = { section = label },
                                label = { Text(label, style = MaterialTheme.typography.labelSmall) },
                                modifier = Modifier.weight(1f))
                        }
                    }
                }
                if (loaded.isFailure || message.isNotBlank()) {
                    Surface(color = MaterialTheme.colorScheme.surfaceVariant, shape = MaterialTheme.shapes.medium) {
                        Text(if (loaded.isFailure) STORAGE_ERROR else message, Modifier.fillMaxWidth().padding(10.dp), style = MaterialTheme.typography.bodyMedium)
                    }
                }
                if (active != null) {
                    OutlinedButton(onClick = { if (!showConfirmation(active, true)) message = "La confirmación ya no está disponible." }) {
                        Text("Abrir confirmación")
                    }
                }
                if (section == "Historial") {
                    LazyColumn(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        item {
                            Text("Historial de instalaciones y consultas", style = MaterialTheme.typography.titleLarge)
                            if (loaded.isSuccess && h.isEmpty()) Text("Todavía no hay resultados guardados.")
                        }
                        items(h, key = { it.id }) { row -> EntryCard(row) }
                    }
                } else {
                    Column(Modifier.verticalScroll(rememberScrollState()).fillMaxWidth().padding(bottom = 16.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        when (section) {
                            "Inicio" -> {
                                Panel("Tu instalador independiente",
                                    "No modifica Luna por sí solo ni necesita Termux, Telegram o Chrome. Las instalaciones se confirman en Android.")
                                val installed = ReleaseFiles.installed(this@MainActivity, LUNA_PACKAGE)
                                Panel("Luna Autónoma", when {
                                    installed == null -> "No está instalada en este dispositivo."
                                    ReleaseFiles.cert(installed) != LUNA_CERT -> "Instalada con un certificado distinto; no se actualizará."
                                    else -> "Versión instalada: " + installed.versionName.orEmpty() + ". Certificado reconocido."
                                })
                                Button(onClick = { section = "Instalaciones" }) { Text("Abrir instalaciones") }
                            }
                            "Instalaciones" -> {
                                Panel("Instalaciones", "Selecciona un ZIP oficial autenticado o un APK local firmado con el certificado conocido de Luna.")
                                Button(onClick = { openBundle.launch(arrayOf("*/*")) }, enabled = !busy && loaded.isSuccess) {
                                    Text("Abrir paquete verificado")
                                }
                                OutlinedButton(onClick = { openApk.launch(arrayOf("*/*")) }, enabled = !busy && loaded.isSuccess) {
                                    Text("Abrir APK de Luna")
                                }
                                Candidate()
                            }
                            "Actualizaciones" -> {
                                Panel("Canal oficial", "Consulta los metadatos de publicación. La descarga es manual y Android confirma cualquier actualización.")
                                Button(onClick = { checkOfficial() }, enabled = !busy) { Text("Buscar actualización") }
                                catalog?.let { record ->
                                    Text("Publicación autenticada · " + record.version)
                                    OutlinedButton(onClick = { stage("Publicación oficial") {
                                        ReleaseFiles.remoteApk(this@MainActivity, record)
                                    } }, enabled = !busy) { Text("Preparar descarga") }
                                }
                                Candidate()
                            }
                            "Notificaciones" -> {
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
                            "Configuración" -> {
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
                                OutlinedButton(onClick = ::authorize) { Text("Permitir instalación en Android") }
                            }
                        }
                    }
                }
            }
        }
    }

    @Composable private fun Candidate() {
        stage?.let {
            Panel("Luna · " + it.release.version, it.source + "\n" +
                if (it.source.startsWith("APK local"))
                    "Certificado y versión verificados. No se cotejó un manifiesto de publicación."
                else "Manifiesto, SHA-256, certificado y versión verificados.")
            if (!mayInstall) {
                OutlinedButton(onClick = ::authorize) { Text("Permitir instalación en Android") }
            }
            Button(onClick = ::begin, enabled = !busy) { Text("Instalar con Android") }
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
