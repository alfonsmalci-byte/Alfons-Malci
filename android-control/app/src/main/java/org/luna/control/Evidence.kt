package org.luna.control
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest
import java.time.Instant

internal const val INSTALLER = "org.luna.installer"
internal const val INSTALLER_PIN = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"
internal const val AUTHORITY = "org.luna.installer.controlhistory"
internal const val ISSUE = "Incidencia #3"
internal const val COMMENTS = "Comentarios GitHub"
internal const val RUNS = "Pruebas GitHub"
internal const val RELEASES = "Releases GitHub"
internal const val HISTORY = "Installer"

internal data class Event(val key: String, val source: String, val at: Long, val kind: String,
                          val title: String, val detail: String)
internal data class Task(val key: String, val title: String, val state: String)
internal data class Evidence(val events: List<Event>, val tasks: List<Task>? = null)
internal data class SourceState(val name: String, val checked: Long, val success: Long,
                                val status: String, val detail: String)
internal class SourceProblem(message: String): IllegalStateException(message)

internal fun clean(input: String, limit: Int): String =
    input.take(limit * 4).map { if (it.isISOControl() || Character.getType(it) == Character.FORMAT.toInt()) ' ' else it }
        .joinToString("").replace(Regex("\\s+"), " ").trim().take(limit)
internal fun sha(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(bytes)
    .joinToString("") { "%02x".format(it.toInt() and 255) }

internal object GitData {
    private val checkbox = Regex("""^\s*[-*+]\s+\[([ xX])]\s+(.+)\s*$""")
    private val actionStates = setOf("queued", "in_progress", "completed", "requested", "waiting", "pending")
    private val knownAssets = setOf("LUNA-Installer.apk", "LUNA-Files.apk", "LUNA-Control.apk", "Luna.apk", "Luna-App.zip")
    private fun date(value: String): Long = runCatching { Instant.parse(value).toEpochMilli() }.getOrNull()
        ?.takeIf { it > 0 } ?: throw SourceProblem("GitHub no informó una fecha válida.")
    private fun id(obj: JSONObject): Long = obj.optLong("id", -1).takeIf { it > 0 }
        ?: throw SourceProblem("GitHub no informó un identificador válido.")
    private fun author(obj: JSONObject): String =
        clean(obj.optJSONObject("user")?.optString("login").orEmpty(), 48).ifBlank { "cuenta no informada" }

    fun issue(body: String): Evidence {
        val o = JSONObject(body)
        if (o.optInt("number") != 3 || o.has("pull_request")) throw SourceProblem("Respuesta distinta de la incidencia #3.")
        val title = clean(o.optString("title"), 160).ifBlank { "Incidencia #3" }
        val state = when (o.optString("state")) {
            "open" -> "Pendiente"
            "closed" -> "Cerrada en GitHub"
            else -> throw SourceProblem("Estado desconocido de la incidencia #3.")
        }
        val updated = date(o.getString("updated_at"))
        val event = Event("issue-3:" + updated, ISSUE, updated, if (state == "Pendiente") "pending" else "task",
            title, "Estado: $state · Cuenta GitHub: " + author(o))
        val tasks = arrayListOf(Task("issue-3", title, state))
        val keys = HashSet<String>()
        var fenced = false
        o.optString("body").lineSequence().take(1000).forEach { line ->
            val start = line.trimStart()
            if (start.startsWith("\u0060\u0060\u0060") || start.startsWith("~~~")) { fenced = !fenced; return@forEach }
            if (fenced || tasks.size >= 101) return@forEach
            val match = checkbox.matchEntire(line) ?: return@forEach
            val item = clean(match.groupValues[2], 180)
            if (item.isNotBlank()) {
                val key = sha(item.encodeToByteArray())
                if (keys.add(key)) tasks.add(Task("check:" + key, item,
                    if (match.groupValues[1].equals("x", true)) "Completada en GitHub" else "Pendiente"))
            }
        }
        return Evidence(listOf(event), tasks)
    }

    fun comments(body: String): Evidence {
        val a = JSONArray(body)
        return Evidence((0 until minOf(a.length(), 30)).map { i ->
            val o = a.getJSONObject(i)
            val date = date(o.optString("updated_at", o.getString("created_at")))
            val note = clean(o.optString("body"), 220).ifBlank { "Sin texto visible." }
            Event("comment-" + id(o) + ":" + date, COMMENTS, date, "comment",
                "Comentario de " + author(o), note)
        })
    }

    fun runs(body: String): Evidence {
        val list = JSONObject(body).getJSONArray("workflow_runs")
        return Evidence((0 until minOf(list.length(), 25)).map { index ->
            val o = list.getJSONObject(index)
            val state = o.optString("status")
            if (state !in actionStates) throw SourceProblem("GitHub no informó un estado de prueba conocido.")
            val end = clean(o.optString("conclusion"), 28).takeUnless { it == "null" }.orEmpty()
            val name = clean(o.optString("name"), 112).ifBlank { "Ejecución de GitHub Actions" }
            val key = id(o)
            val branch = clean(o.optString("head_branch"), 75).ifBlank { "sin rama informada" }
            val updated = date(o.getString("updated_at"))
            Event("run-" + key + ":" + state + ":" + end + ":" + o.optInt("run_attempt"), RUNS, updated,
                if (state == "completed" && end in setOf("failure", "timed_out", "action_required", "startup_failure")) "error"
                else if (state == "completed" && end == "success") "verified" else if (state == "completed") "run" else "pending",
                name, "Ejecución #$key · $branch · $state" + (if (end.isBlank()) "" else " / $end") +
                    ". Resultado de GitHub Actions; no confirma pruebas en un teléfono.")
        })
    }

    fun releases(body: String): Evidence {
        val a = JSONArray(body)
        return Evidence((0 until minOf(a.length(), 20)).mapNotNull { index ->
            val o = a.getJSONObject(index)
            if (o.optBoolean("draft") || o.optBoolean("prerelease")) return@mapNotNull null
            val tag = clean(o.optString("tag_name"), 72).ifBlank { return@mapNotNull null }
            val assets = o.optJSONArray("assets") ?: return@mapNotNull null
            val names = (0 until minOf(assets.length(), 100)).map { assets.getJSONObject(it).optString("name") }
                .filter { it in knownAssets }.distinct().sorted()
            if (names.isEmpty()) return@mapNotNull null
            Event("release-" + id(o) + ":" + sha(names.joinToString("|").encodeToByteArray()),
                RELEASES, date(o.getString("published_at")), "release", "Publicación " + tag,
                names.joinToString(", ") + ". Metadatos de publicación; Control no descargó ni verificó la firma de esos archivos.")
        })
    }
}
