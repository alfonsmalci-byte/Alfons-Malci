package org.luna.control
import org.junit.Assert.*
import org.junit.Test
import org.json.JSONObject

class GitDataTest {
    @Test fun onlyExplicitChecklistIsTasks() {
        val issue = JSONObject().put("number",3).put("title","Luna").put("state","open")
            .put("updated_at","2026-12-13T21:16:00Z").put("body","- [ ] Pendiente\n- [x] Hecha\n~~~\n- [x] Código\n~~~\nNo es una tarea")
        val evidence = GitData.issue(issue.toString())
        assertEquals(listOf("Pendiente","Pendiente","Completada en GitHub"),evidence.tasks?.map { it.state })
        assertEquals(1,evidence.events.size)
        issue.put("number",4)
        assertThrows(SourceProblem::class.java) { GitData.issue(issue.toString()) }
    }
    @Test fun actionsOnlyClaimVerifiedWorkflowResult() {
        val run = """{"workflow_runs":[{"id":42,"updated_at":"2026-12-13T21:16:00Z","status":"completed","conclusion":"success","name":"Build","head_branch":"test"}]}"""
        val entry = GitData.runs(run).events.single()
        assertEquals("verified",entry.kind)
        assertTrue(entry.detail.contains("no confirma pruebas en un teléfono"))
    }
    @Test fun releasesRequireAnExplicitKnownAsset() {
        val items = """[{"id":40,"tag_name":"v1","published_at":"2026-12-13T21:16:00Z","assets":[{"name":"untrusted.apk"}]},{"id":41,"tag_name":"v2","published_at":"2026-12-13T21:16:00Z","assets":[{"name":"LUNA-Files.apk"}]},{"id":42,"draft":true,"tag_name":"v3","published_at":"2026-12-13T21:16:00Z","assets":[{"name":"LUNA-Control.apk"}]}]"""
        val result = GitData.releases(items).events.single()
        assertEquals("Publicación v2",result.title)
        assertTrue(result.detail.contains("no descargó ni verificó"))
    }
    @Test fun untrustedDisplayControlsAreRemoved() {
        assertEquals("abc d e",clean("abc\u202ed\ne",80))
    }
}
