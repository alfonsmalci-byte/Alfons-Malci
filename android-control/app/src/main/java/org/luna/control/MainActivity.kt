package org.luna.control
import android.Manifest
import android.os.Build
import android.os.Bundle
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
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import java.text.DateFormat
import java.util.Date
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.withContext

class MainActivity : ComponentActivity() {
    private enum class Tab(val label: String) {
        HOME("Inicio"), ACTIVITY("Actividad"), TASKS("Tareas"), APPS("Apps"), ALERTS("Avisos"), SETTINGS("Ajustes")
    }
    private data class Snapshot(val states: List<SourceState>,val events: List<Event>,val alerts: List<Event>,
                                val tasks: List<Task>,val apps: List<AppState>)
    private var data by mutableStateOf<Snapshot?>(null)
    private var tab by mutableStateOf(Tab.HOME)
    private var state by mutableStateOf("")
    private var busy by mutableStateOf(false)
    private var cachedError by mutableStateOf(false)
    private var frequency by mutableStateOf(0)
    private var notifyEnabled by mutableStateOf(true)
    private var notifyPermission by mutableStateOf(false)
    private var limit by mutableStateOf(100)
    private var activityFilter by mutableStateOf("Todo")
    private val request = registerForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        notifyPermission = allowed
        state = if (allowed) "Android autorizó las notificaciones." else "Android no concedió avisos; siguen visibles en Control."
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        syncSettings()
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFFD8B8FF),onPrimary = Color(0xFF3A2156),
                background = Color(0xFF14111C),surface = Color(0xFF241F31),secondary = Color(0xFFCABDDC))) {
                Screen()
            }
        }
        lifecycleScope.launch { Store.changed.collect { load() } }
    }
    override fun onResume() {
        super.onResume()
        syncSettings()
        lifecycleScope.launch { load() }
    }
    private fun syncSettings() {
        frequency = Checks.cadence(this)
        notifyEnabled = Checks.notices(this)
        notifyPermission = Checks.permission(this)
    }
    private suspend fun load() {
        try {
            val max = limit
            data = withContext(Dispatchers.IO) {
                val store = Store(this@MainActivity)
                Snapshot(store.states(),store.events(max),store.events(max,"alerts"),store.tasks(),appStates(this@MainActivity))
            }
            cachedError = false
        } catch (e: CancellationException) { throw e }
        catch (_: Exception) { cachedError = true }
    }
    private fun consult(sources: List<String>) {
        if (busy) return
        busy = true
        state = if (sources == listOf(HISTORY)) "Leyendo historial de Installer…" else "Consultando fuentes públicas de GitHub…"
        lifecycleScope.launch {
            try {
                val (correct,failed) = Checks.refresh(this@MainActivity,sources)
                if (sources == listOf(HISTORY) && failed == 1) {
                    state = withContext(Dispatchers.IO) { Store(this@MainActivity).states().firstOrNull { it.name == HISTORY }?.detail.orEmpty() }
                } else state = correct.toString() + " fuentes consultadas · " + failed + " no disponibles."
                load()
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { state = "No se pudo guardar la consulta. No se borró la evidencia local." }
            finally { busy = false }
        }
    }
    private fun date(value: Long) = DateFormat.getDateTimeInstance(DateFormat.SHORT,DateFormat.SHORT).format(Date(value))
    @OptIn(ExperimentalLayoutApi::class)
    @Composable private fun Screen() {
        val scroll = rememberLazyListState()
        LaunchedEffect(tab) { scroll.scrollToItem(0) }
        val snap = data
        val installer = snap?.states?.firstOrNull { it.name == HISTORY }
        Scaffold { pad ->
            LazyColumn(state = scroll,modifier = Modifier.fillMaxSize().padding(pad).padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(9.dp)) {
                item {
                    Text("LUNA Control",Modifier.padding(top = 12.dp),style = MaterialTheme.typography.headlineMedium,
                        fontWeight = FontWeight.Bold)
                    Text("Estado y resultados de tus aplicaciones Luna.",color = MaterialTheme.colorScheme.secondary)
                }
                item {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Tab.entries.forEach { option ->
                            FilterChip(selected = tab == option,onClick = { tab = option },
                                label = { Text(option.label,softWrap = false) })
                        }
                    }
                }
                if (state.isNotBlank()) item { Panel(if (busy) "Consulta en curso" else "Resultado",state) }
                if (busy) item { LinearProgressIndicator(modifier = Modifier.fillMaxWidth()) }
                if (cachedError) item { Panel("Historial local no disponible","Control no borró el archivo de la base de datos.") }
                when (tab) {
                    Tab.HOME -> {
                        item {
                            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                Panel("Fuentes públicas","Lee la incidencia #3, sus comentarios, las últimas ejecuciones y releases de GitHub. No lee chats privados de ChatGPT, Dot ni Codex ni interpreta declaraciones como pruebas.")
                                Button(onClick = { consult(Checks.githubSources) },enabled = !busy && !cachedError) { Text("Consultar GitHub") }
                                Panel("Historial de Installer", installer?.detail
                                    ?: "Aún no consultado. Android y ambas firmas controlan el acceso.")
                                OutlinedButton(onClick = { consult(listOf(HISTORY)) },enabled = !busy && !cachedError) {
                                    Text("Leer historial de Installer")
                                }
                            }
                        }
                        items(snap?.states.orEmpty(),key = { it.name }) { source -> SourceCard(source) }
                    }
                    Tab.ACTIVITY -> {
                        item {
                            Panel("Historial permanente","Son registros recibidos de fuentes precisas. Los comentarios se atribuyen a la cuenta que muestra GitHub, no a un agente supuesto.")
                            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("Todo","Installer","GitHub","Resultados verificados").forEach { kind ->
                                    FilterChip(selected = activityFilter == kind,onClick = { activityFilter = kind },
                                        label = { Text(kind,softWrap = false) })
                                }
                            }
                        }
                        val all = snap?.events.orEmpty()
                        val visible = all.filter { row -> when (activityFilter) {
                            "Installer" -> row.source == HISTORY
                            "GitHub" -> row.source != HISTORY
                            "Resultados verificados" -> row.source == RUNS && row.kind == "verified"
                            else -> true
                        } }
                        if (visible.isEmpty()) item {
                            Text(if (activityFilter == "Installer" && installer?.success == 0L)
                                installer?.detail.orEmpty() else "No hay registros guardados en esta vista.")
                        }
                        items(visible,key = { it.key }) { e -> EventCard(e) }
                        if (all.size >= limit && limit < 10_000) item {
                            OutlinedButton(onClick = { limit += 100; lifecycleScope.launch { load() } }) { Text("Ver más registros") }
                        }
                    }
                    Tab.TASKS -> {
                        item { Panel("Seguimiento de la incidencia #3","Muestra su estado y las casillas que GitHub registra. Una incidencia cerrada no prueba que una app funcione.") }
                        if (snap?.tasks.isNullOrEmpty()) item { Text("Todavía no hay tareas consultadas.") }
                        items(snap?.tasks.orEmpty(),key = { it.key }) { task -> Panel(task.title,task.state) }
                        item { Panel("Trabajos de GitHub Actions",
                            "Últimos estados observados por ejecución. Un resultado de GitHub no certifica el teléfono.") }
                        val runs = snap?.events.orEmpty().filter { it.source == RUNS }
                            .groupBy { it.key.substringAfter("run-").substringBefore(':') }
                            .values.map { group -> group.maxWith(compareBy<Event> {
                                it.key.substringAfterLast(':').toIntOrNull() ?: 0
                            }.thenBy { it.at }.thenBy { it.kind != "pending" }) }
                            .sortedByDescending { it.at }
                        if (runs.isEmpty()) item { Text("Todavía no hay ejecuciones consultadas.") }
                        items(runs,key = { "task-" + it.key }) { run ->
                            val label = when (run.kind) {
                                "pending" -> "Pendiente o en curso en GitHub"
                                "verified" -> "Completada con éxito en GitHub"
                                "error" -> "Terminó con error en GitHub"
                                else -> "Terminó en GitHub"
                            }
                            Panel(run.title,label + "\n" + run.detail)
                        }
                    }
                    Tab.APPS -> {
                        item { Panel("Estado en este teléfono","Versiones que Android informa de las cuatro aplicaciones Luna. No son pruebas de funcionamiento.") }
                        items(snap?.apps.orEmpty(),key = { it.name }) { app -> Panel(app.name,app.status) }
                        item { OutlinedButton(onClick = { lifecycleScope.launch { load() } }) { Text("Actualizar estado local") } }
                    }
                    Tab.ALERTS -> {
                        item { Panel("Avisos","Nuevas publicaciones, fallos registrados y avisos propios de Luna. Control no accede a notificaciones de otras apps.") }
                        val failed = snap?.states.orEmpty().filter { it.status == "No disponible" }
                        items(failed,key = { "failure-" + it.name }) { error -> SourceCard(error) }
                        if (snap?.alerts.isNullOrEmpty()) item { Text("No hay avisos archivados en esta vista.") }
                        val alerts = snap?.alerts.orEmpty()
                        items(alerts,key = { it.key }) { event -> EventCard(event) }
                        if (alerts.size >= limit && limit < 10_000) item {
                            OutlinedButton(onClick = { limit += 100; lifecycleScope.launch { load() } }) { Text("Ver más avisos") }
                        }
                    }
                    Tab.SETTINGS -> item {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Panel("Frecuencia de consultas","La revisión automática se activa aquí y usa solo redes no medidas. Android decide la hora efectiva. Nunca instala ni descarga APK.")
                            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf(0 to "Sin consultas automáticas",24 to "Cada día",168 to "Cada semana").forEach { (hours,label) ->
                                    FilterChip(selected = hours == frequency,onClick = {
                                        runCatching { Checks.schedule(this@MainActivity,hours) }.onSuccess { frequency = hours }
                                            .onFailure { state = "Android no pudo programar la consulta." }
                                    },label = { Text(label,softWrap = false) })
                                }
                            }
                            Panel("Avisos de Android",when {
                                !notifyEnabled -> "Desactivados en Control."
                                notifyPermission -> "Permitidos para LUNA Control."
                                else -> "Android todavía no ha autorizado las notificaciones."
                            })
                            if (Build.VERSION.SDK_INT >= 33 && !notifyPermission && notifyEnabled) {
                                OutlinedButton(onClick = { request.launch(Manifest.permission.POST_NOTIFICATIONS) }) {
                                    Text("Permitir notificaciones")
                                }
                            }
                            OutlinedButton(onClick = {
                                notifyEnabled = !notifyEnabled
                                Checks.setNotices(this@MainActivity,notifyEnabled)
                            }) { Text(if (notifyEnabled) "Desactivar avisos" else "Activar avisos") }
                        }
                    }
                }
                item { Column(Modifier.padding(bottom = 16.dp)) {} }
            }
        }
    }
    @Composable private fun SourceCard(source: SourceState) {
        Panel(source.name + " · " + source.status,
            source.detail + "\nÚltimo intento: " + date(source.checked) +
                (if (source.success > 0) "\nÚltima evidencia: " + date(source.success) else "\nSin evidencia previa."))
    }
    @Composable private fun EventCard(e: Event) {
        Panel(e.title,e.source + " · " + date(e.at) + "\n" + e.detail)
    }
    @Composable private fun Panel(title: String, detail: String) {
        Card(Modifier.fillMaxWidth(),colors = CardDefaults.cardColors(containerColor = Color(0xFF2D233A))) {
            Column(Modifier.padding(14.dp),verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(title,style = MaterialTheme.typography.titleMedium,fontWeight = FontWeight.SemiBold)
                Text(detail,style = MaterialTheme.typography.bodyMedium)
            }
        }
    }
}
