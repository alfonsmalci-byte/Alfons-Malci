package org.luna.files

import android.app.Activity
import android.content.ClipData
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.StatFs
import android.text.format.Formatter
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
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.text.DateFormat
import java.util.Date

class MainActivity : ComponentActivity() {
    private companion object { val io = Mutex() }
    private lateinit var storage: Storage
    private lateinit var vault: Vault
    private data class Destination(val doc: Match? = null, val move: Boolean = false, val snapshot: Snapshot? = null)
    private var target: Destination? = null
    private var page by mutableStateOf(AppPage.EXPLORER)
    private var stack by mutableStateOf<List<Doc>>(emptyList())
    private var storedRoots by mutableStateOf<List<Uri>>(emptyList())
    private var listed by mutableStateOf(DocList(emptyList(), false))
    private var selected by mutableStateOf<Match?>(null)
    private var query by mutableStateOf("")
    private var matches by mutableStateOf<Search?>(null)
    private var filter by mutableStateOf(Category.ALL)
    private var duplicates by mutableStateOf<DuplicateReport?>(null)
    private var archive by mutableStateOf<List<Snapshot>>(emptyList())
    private var report by mutableStateOf<List<String>?>(null)
    private var editing by mutableStateOf<Match?>(null)
    private var newName by mutableStateOf("")
    private var removal by mutableStateOf<Removal?>(null)
    private var busy by mutableStateOf(false)
    private var status by mutableStateOf("")
    private val byteProgress = MutableStateFlow<Long?>(null)
    private enum class AppPage(val label: String) {
        EXPLORER("Explorar"), DUPLICATES("Duplicados"), VAULT("Papelera y copias"), STORAGE("Almacenamiento")
    }
    private val choose = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val action = target
        target = null
        if (result.resultCode != Activity.RESULT_OK) return@registerForActivityResult
        val data = result.data ?: return@registerForActivityResult
        val uri = data.data ?: return@registerForActivityResult
        val flags = data.flags
        if (action == null) {
            work("Abriendo carpeta…", { val root = storage.grant(uri, flags); root to storage.children(root) }) { (root,list) ->
                storage.persistRoot(root.tree)
                storedRoots = storage.roots()
                showFolder(listOf(root), list)
                status = "Carpeta autorizada: " + root.name
            }
        } else {
            destination(uri, flags, action)
        }
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        enableEdgeToEdge()
        storage = Storage(this)
        vault = Vault(this)
        storedRoots = storage.roots()
        storage.saved()?.let { reopen(it) }
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFFA8DEFF), onPrimary = Color(0xFF082F42),
                background = Color(0xFF101A20), surface = Color(0xFF17272F),
                surfaceVariant = Color(0xFF223A44), secondary = Color(0xFFB4CFD9))) { Screen() }
        }
    }
    private fun picker(dest: Destination? = null) {
        if (busy) return
        target = dest
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or Intent.FLAG_GRANT_PREFIX_URI_PERMISSION)
        runCatching { choose.launch(intent) }.onFailure { target = null; status = "Android no ofrece un selector de carpetas." }
    }
    private fun <T> work(label: String, action: () -> T, done: (T) -> Unit) {
        if (busy) return
        busy = true
        status = label
        byteProgress.value = null
        lifecycleScope.launch {
            try {
                val value = io.withLock { withContext(Dispatchers.IO) { action() } }
                status = ""
                done(value)
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                status = (e as? FileProblem)?.message ?: if (e is SecurityException)
                    "Android ya no concede acceso a este elemento."
                else "El proveedor no pudo completar la operación. Revisa los archivos antes de reintentar."
            } finally { busy = false; byteProgress.value = null }
        }
    }
    private fun progress(bytes: Long) { byteProgress.value = bytes }

    private fun showFolder(path: List<Doc>, list: DocList) {
        stack = path
        listed = list
        matches = null
        query = ""
        selected = null
        page = AppPage.EXPLORER
    }
    private fun reopen(uri: Uri) = work("Leyendo carpeta…", {
        val root = storage.root(uri)
        root to storage.children(root)
    }) { (root, list) ->
        storage.persistRoot(root.tree)
        showFolder(listOf(root), list)
    }
    private fun inside(path: List<Doc>) {
        val folder = path.lastOrNull() ?: return
        work("Leyendo carpeta…", { storage.children(folder) }) { list -> showFolder(path, list) }
    }
    private fun refresh(folder: Doc): DocList? = runCatching { storage.children(folder) }.getOrNull()
    private fun startSearch() {
        val root = stack.lastOrNull() ?: return
        val needle = query.trim()
        if (needle.isBlank()) { matches = null; return }
        work("Buscando nombres…", { storage.scan(root, needle) }) { matches = it }
    }
    private fun scanDuplicates() {
        val root = stack.lastOrNull() ?: return
        work("Calculando SHA-256 de archivos seleccionados…", { storage.duplicates(root) }) {
            duplicates = it
            page = AppPage.DUPLICATES
        }
    }

    private fun destination(uri: Uri, flags: Int, action: Destination) {
        if (action.snapshot != null) {
            work("Restaurando y verificando copia…", {
                val dir = storage.grant(uri, flags)
                storage.restore(action.snapshot, dir, vault, ::progress)
            }) { restored ->
                storedRoots = storage.roots()
                status = "Copia restaurada y verificada: " + restored.name
            }
        } else if (action.doc != null) {
            val selection = action.doc
            work("Copiando y comprobando SHA-256…", {
                val dir = storage.grant(uri, flags)
                storage.copy(selection.doc, dir, ::progress)
            }) { saved ->
                storedRoots = storage.roots()
                status = "Copia verificada: " + saved.doc.name
                if (action.move) removal = Removal(selection.doc, selection.parent, copy = saved)
            }
        }
    }
    private fun save(selection: Match, trash: Boolean) {
        work("Guardando una copia de recuperación…", { vault.save(storage, selection.doc, trash, ::progress) }) { saved ->
            archive = vault.all()
            status = "Copia interna comprobada."
            if (trash) removal = Removal(selection.doc, selection.parent, recovery = saved)
        }
    }
    private fun remove(request: Removal) {
        val active = stack.lastOrNull()
        removal = null
        work("Comprobando nuevamente las huellas…", {
            storage.removeConfirmed(request, vault)
            val archived = request.recovery?.let { runCatching { vault.markTrash(it) }.isSuccess } ?: true
            val refreshed = active?.let(::refresh)
            Triple(archived, refreshed, vault.all())
        }) { (archived, refreshed, updated) ->
            refreshed?.let { listed = it }
            selected = null
            matches = null
            duplicates = null
            archive = updated
            status = if (request.copy != null) "Archivo movido; la copia verificada sigue en el destino."
            else if (archived) "Original retirado. Puedes restaurar la copia desde Papelera y copias."
            else "Original retirado. La copia de recuperación sigue disponible."
        }
    }
    private fun rename(selection: Match) {
        val requested = newName
        val active = stack.lastOrNull()
        editing = null
        work("Comprobando el nombre…", {
            val renamed = storage.rename(selection.doc, selection.parent, requested)
            renamed to active?.let(::refresh)
        }) { (renamed, refreshed) ->
            refreshed?.let { listed = it }
            selected = Match(renamed, selection.folder, selection.parent)
            matches = null
            duplicates = null
            status = "Nombre: " + renamed.name
        }
    }
    private fun share(doc: Doc) {
        if (doc.virtual || doc.folder) { status = "El proveedor no ofrece un archivo completo que se pueda compartir."; return }
        val intent = Intent(Intent.ACTION_SEND).setType(doc.mime).putExtra(Intent.EXTRA_STREAM, doc.uri).apply {
            clipData = ClipData.newRawUri(doc.name, doc.uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        runCatching { startActivity(Intent.createChooser(intent, "Compartir archivo")) }
            .onFailure { status = "Android no encontró una aplicación para compartir este archivo." }
    }

    @OptIn(ExperimentalLayoutApi::class)
    @Composable private fun Screen() {
        val bytes by byteProgress.collectAsState()
        val scroll = rememberLazyListState()
        LaunchedEffect(selected?.doc?.identity, page) { if (selected != null || page != AppPage.EXPLORER) scroll.scrollToItem(0) }
        Scaffold { pad ->
            LazyColumn(Modifier.fillMaxSize().padding(pad).padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(9.dp), state = scroll) {
                item {
                    Text("LUNA Files", Modifier.padding(top = 12.dp), style = MaterialTheme.typography.headlineMedium,
                        fontWeight = FontWeight.Bold)
                    Text("Solo carpetas que eliges en Android.", color = MaterialTheme.colorScheme.secondary)
                }
                item {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        AppPage.entries.forEach { tab ->
                            FilterChip(selected = page == tab, onClick = {
                                page = tab
                                if (tab == AppPage.VAULT) archive = vault.all()
                            }, label = { Text(tab.label, softWrap = false) })
                        }
                    }
                }
                if (status.isNotBlank()) item {
                    Surface(color = MaterialTheme.colorScheme.surfaceVariant, shape = MaterialTheme.shapes.medium) {
                        Text(status, Modifier.fillMaxWidth().padding(10.dp))
                    }
                }
                if (busy) item {
                    Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        bytes?.let { Text(it.toString() + " bytes leídos") }
                        LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                    }
                }
                when (page) {
                    AppPage.EXPLORER -> {
                        selected?.let { row -> item { Details(row) } }
                        item {
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(onClick = { picker() }, enabled = !busy) { Text("Elegir carpeta") }
                                val dir = stack.lastOrNull()
                                if (dir == null) Text("Todavía no elegiste ninguna carpeta.")
                                else {
                                    Text(stack.joinToString(" / ") { it.name }, style = MaterialTheme.typography.titleMedium)
                                    if (stack.size > 1) TextButton(onClick = { inside(stack.dropLast(1)) }, enabled = !busy) {
                                        Text("Subir carpeta")
                                    }
                                    OutlinedTextField(query, { query = it; if (it.isBlank()) matches = null },
                                        modifier = Modifier.fillMaxWidth(), label = { Text("Buscar nombres") },
                                        enabled = !busy, singleLine = true)
                                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(onClick = ::startSearch, enabled = !busy && query.isNotBlank()) { Text("Buscar") }
                                        OutlinedButton(onClick = ::scanDuplicates, enabled = !busy) { Text("Buscar duplicados") }
                                    }
                                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                        Category.entries.forEach { cat ->
                                            FilterChip(selected = filter == cat, onClick = { filter = cat },
                                                label = { Text(cat.label, softWrap = false) })
                                        }
                                    }
                                    matches?.let { result ->
                                        Text(result.docs.size.toString() + " nombres encontrados · " + result.visited + " elementos vistos.")
                                        if (result.partial) Text("Búsqueda parcial: límite de carpetas o archivos, o acceso incompleto.")
                                    } ?: if (listed.limited) Text("Vista limitada a 500 elementos. La carpeta contiene más.") else Unit
                                }
                            }
                        }
                        val active = stack.lastOrNull()
                        val found = matches?.docs ?: if (active == null) emptyList() else listed.docs.map { Match(it, active.name, active) }
                        val rows = found.filter { it.doc.folder || filter == Category.ALL || it.doc.kind == filter }
                        if (active != null && rows.isEmpty()) item { Text("No hay elementos en esta vista.") }
                        items(rows, key = { it.doc.identity }) { match ->
                            FileRow(match, matches != null) {
                                if (match.doc.folder) inside(stack + match.doc) else { selected = match; report = null }
                            }
                        }
                    }
                    AppPage.DUPLICATES -> {
                        item {
                            Panel("Duplicados exactos", "Se comparan SHA-256 y tamaño. Solo se reportan coincidencias; no se elimina nada.")
                            OutlinedButton(onClick = ::scanDuplicates, enabled = !busy && stack.isNotEmpty()) { Text("Buscar duplicados") }
                        }
                        val result = duplicates
                        if (result != null) {
                            item {
                                Text(result.groups.size.toString() + " grupos · " + result.read + " archivos comprobados · " + result.skipped + " omitidos.")
                                if (result.partial || result.skipped > 0) Text("Resultado parcial. No se comprobó todo el contenido.")
                            }
                            result.groups.forEachIndexed { index, group ->
                                item {
                                    Column(Modifier.fillMaxWidth().padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        Text("Grupo " + (index + 1), fontWeight = FontWeight.Bold)
                                        group.forEach { match -> Text(match.doc.name + " · " + match.folder) }
                                    }
                                }
                            }
                        } else item { Text("Todavía no se comprobó ninguna carpeta.") }
                    }
                    AppPage.VAULT -> {
                        item {
                            Panel("Papelera y copias", "Copias internas verificadas para recuperar archivos. Al desinstalar LUNA Files, Android elimina estas copias. Restaurar no sobrescribe.")
                            if (archive.isEmpty()) Text("No hay copias guardadas.")
                        }
                        items(archive, key = { it.id }) { saved ->
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text(saved.name, fontWeight = FontWeight.Bold)
                                    Text(saved.kind + " · " + saved.proof.bytes + " bytes · " +
                                        DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(saved.created)))
                                    OutlinedButton(onClick = {
                                        status = "Elegir destino de la restauración."
                                        picker(Destination(snapshot = saved))
                                    }, enabled = !busy) { Text("Restaurar copia") }
                                }
                            }
                        }
                    }
                    AppPage.STORAGE -> {
                        item {
                            val free = runCatching { StatFs(filesDir.absolutePath).availableBytes }.getOrDefault(0L)
                            Panel("Almacenamiento", "Espacio libre en el volumen de la app: " +
                                Formatter.formatFileSize(this@MainActivity, free) + ".\nCopias internas: " +
                                Formatter.formatFileSize(this@MainActivity, vault.used()) + " de 192 MiB.\nNo se consulta el resto del dispositivo ni el espacio total del proveedor.")
                            val selected = listed.docs.filterNot { it.folder }
                            val calculated = selected.mapNotNull { it.size }.sum()
                            Panel("Carpeta visible", selected.size.toString() + " archivos en la lista, " +
                                Formatter.formatFileSize(this@MainActivity, calculated) + " informados por el proveedor. " +
                                "No es el tamaño de todo el árbol.")
                            Text("Carpetas que autorizaste", style = MaterialTheme.typography.titleMedium)
                        }
                        items(storedRoots, key = { it.toString() }) { uri ->
                            val folder = runCatching { storage.root(uri).name }.getOrDefault("Carpeta no disponible")
                            OutlinedButton(onClick = { reopen(uri) }, enabled = !busy) { Text(folder) }
                        }
                    }
                }
                item { Column(Modifier.height(16.dp)) {} }
            }
        }
        editing?.let { edit ->
            AlertDialog(onDismissRequest = { editing = null }, title = { Text("Renombrar archivo") },
                text = { OutlinedTextField(newName, { newName = it }, singleLine = true, label = { Text("Nuevo nombre") }) },
                confirmButton = { TextButton(onClick = { rename(edit) }) { Text("Guardar nombre") } },
                dismissButton = { TextButton(onClick = { editing = null }) { Text("Cancelar") } })
        }
        removal?.let { request ->
            AlertDialog(onDismissRequest = { removal = null }, title = { Text("¿Quitar original?") },
                text = { Text("Ya hay una copia verificada de «" + request.source.name +
                    "». Android retirará el original solo si confirmas. Si cancelas, ambas copias quedan intactas.") },
                confirmButton = { TextButton(onClick = { remove(request) }) { Text("Quitar original") } },
                dismissButton = { TextButton(onClick = {
                    removal = null
                    status = "Se conservó el original y la copia."
                }) { Text("Conservar original") } })
        }
    }

    @Composable private fun FileRow(row: Match, path: Boolean, click: () -> Unit) {
        val doc = row.doc
        OutlinedButton(onClick = click, enabled = !busy, modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.fillMaxWidth()) {
                Text(doc.name, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text((if (doc.folder) "Carpeta" else doc.kind.label + if (doc.size != null) " · " + doc.size + " bytes" else "") +
                    if (path) " · " + row.folder else "", style = MaterialTheme.typography.bodySmall)
            }
        }
    }

    @OptIn(ExperimentalLayoutApi::class)
    @Composable private fun Details(row: Match) {
        val doc = row.doc
        Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFF203741))) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                Text(doc.name, fontWeight = FontWeight.Bold)
                Text("Archivo seleccionado · " + doc.kind.label)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    OutlinedButton(onClick = {
                        work("Inspección local…", { storage.inspect(doc) }) { report = it }
                    }, enabled = !busy && !doc.virtual) { Text("Inspeccionar") }
                    OutlinedButton(onClick = { status = "Elegir destino de la copia."; picker(Destination(doc = row)) },
                        enabled = !busy && !doc.virtual) { Text("Copiar") }
                    OutlinedButton(onClick = { newName = doc.name; editing = row },
                        enabled = !busy && doc.supports(android.provider.DocumentsContract.Document.FLAG_SUPPORTS_RENAME)) { Text("Renombrar") }
                    OutlinedButton(onClick = { share(doc) }, enabled = !busy && !doc.virtual) { Text("Compartir") }
                    OutlinedButton(onClick = { status = "Elegir destino del movimiento."; picker(Destination(doc = row, move = true)) },
                        enabled = !busy && !doc.virtual) { Text("Mover") }
                    OutlinedButton(onClick = { save(row, true) }, enabled = !busy && !doc.virtual) { Text("Enviar a papelera") }
                    OutlinedButton(onClick = { save(row, false) }, enabled = !busy && !doc.virtual) { Text("Guardar copia") }
                    TextButton(onClick = { selected = null; report = null }, enabled = !busy) { Text("Cerrar detalle") }
                }
                report?.let { list -> Column(verticalArrangement = Arrangement.spacedBy(4.dp)) { list.forEach { Text(it) } } }
            }
        }
    }
    @Composable private fun Panel(title: String, body: String) {
        Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFF203741))) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                Text(body, style = MaterialTheme.typography.bodyMedium)
            }
        }
    }
}
