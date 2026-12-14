package org.luna.installer

internal data class ControlEvent(val id: Long, val at: Long, val kind: String, val title: String, val detail: String)

/** Only fixed descriptions may cross the app boundary. Unknown local text is never exported. */
internal object ControlHistoryRedaction {
    fun event(id: Long, at: Long, pkg: String, status: String): ControlEvent {
        val name = when (pkg) {
            INSTALLER_PACKAGE -> "LUNA Installer"
            LUNA_PACKAGE -> "Luna Autónoma"
            FILES_PACKAGE -> "LUNA Files"
            CONTROL_PACKAGE -> "LUNA Control"
            else -> "Aplicación"
        }
        val row = when (status) {
            "Instalado" -> Triple("installation", "Instalación completada", "Android confirmó el paquete instalado.")
            "Actualizado" -> Triple("update", "Actualización completada", "Android confirmó la versión y el certificado.")
            "Actualización disponible" -> Triple("notification", "Actualización disponible", "El catálogo autenticado registró una versión disponible.")
            "Descargado y verificado" -> Triple("download", "Descarga verificada", "Huella, certificado y versión comprobados.")
            "Descargando" -> Triple("pending", "Descarga en preparación", "Installer registró el inicio de la descarga.")
            CatalogRangePolicy.PAUSED -> Triple("pending", "Descarga pausada", "Installer puede retomar la descarga en una red apta.")
            "Confirmación pendiente", "Instalando" ->
                Triple("pending", "Instalación pendiente", "La operación está pendiente de Android.")
            "Cancelado" -> Triple("event", "Instalación cancelada", "La instalación no se completó.")
            "No confirmado" ->
                Triple("error", "Instalación sin confirmar", "No se pudo confirmar el resultado con Android.")
            "Catálogo comprobado" -> Triple("catalog", "Catálogo comprobado", "La consulta del catálogo registró un resultado.")
            "Sin catálogo verificado", "Sin publicación verificada", "Publicación no disponible" ->
                Triple("error", "Publicación no verificada", "Installer no confirmó una publicación autorizada.")
            "Error de red" -> Triple("error", "Error de red", "No se pudo completar la consulta.")
            "Paquete rechazado", "Descarga rechazada" ->
                Triple("error", "Paquete rechazado", "Installer no aceptó el paquete.")
            "Descarga interrumpida" -> Triple("error", "Descarga interrumpida", "La descarga no se completó.")
            "Error de instalación", "Instalación no iniciada" ->
                Triple("error", "Error de instalación", "Android o Installer no completaron la instalación.")
            else -> Triple("event", "Actividad de Installer", "Consulta los detalles en LUNA Installer.")
        }
        return ControlEvent(id, at, row.first, row.second, name + " · " + row.third)
    }
}
