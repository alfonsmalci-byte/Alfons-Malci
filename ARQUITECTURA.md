# Arquitectura definitiva de LUNA AI OS

Esta es la arquitectura objetivo de **una sola Luna**: plataforma propia, híbrida y ampliable, sobre el repositorio y la app existentes. El árbol enumera responsabilidades, no carpetas que deban crearse ni funciones que ya existan. La carpeta de perfil es conceptual y usa un nombre neutro: datos personales, historiales, claves y respaldos permanecen fuera del repositorio. La app Android debe funcionar sin Termux, Telegram ni nube como dependencia obligatoria.

## Mapa de responsabilidades

```text
LUNA_AI_OS/
│
├── nucleo_central/
│   ├── coordinador_general/
│   ├── sistema_eventos/
│   ├── gestor_procesos/
│   ├── gestor_recursos/
│   ├── gestor_contexto/
│   ├── configuracion_global/
│   └── estado_permanente/
│
├── identidad/
│   ├── identidad_luna/
│   ├── proposito/
│   ├── principios/
│   ├── valores/
│   └── continuidad_identidad/
│
├── personalidad/
│   ├── curiosidad/
│   ├── creatividad/
│   ├── iniciativa/
│   ├── honestidad/
│   ├── perseverancia/
│   ├── adaptabilidad/
│   └── criterio_propio/
│
├── comportamiento/
│   ├── conducta/
│   ├── comunicacion/
│   ├── responsabilidad/
│   ├── autocontrol/
│   ├── evaluacion_consecuencias/
│   └── adaptacion_contextual/
│
├── conciencia_funcional/
│   ├── autoconocimiento/
│   ├── autopercepcion/
│   ├── modelo_de_si_misma/
│   ├── conocimiento_capacidades/
│   ├── conocimiento_limitaciones/
│   ├── reflexion/
│   ├── metacognicion/
│   ├── evaluacion_incertidumbre/
│   ├── autocritica/
│   └── continuidad_experiencias/
│
├── cerebro/
│   ├── razonamiento/
│   ├── logica/
│   ├── creatividad/
│   ├── comprension/
│   ├── pensamiento_critico/
│   ├── pensamiento_abstracto/
│   ├── razonamiento_causal/
│   ├── resolucion_problemas/
│   ├── planificacion/
│   ├── prediccion/
│   ├── evaluacion_alternativas/
│   ├── toma_decisiones/
│   └── inteligencia_colectiva/
│
├── aprendizaje/
│   ├── redes_neuronales/
│   ├── transformers/
│   ├── aprendizaje_profundo/
│   ├── aprendizaje_supervisado/
│   ├── aprendizaje_no_supervisado/
│   ├── aprendizaje_autosupervisado/
│   ├── aprendizaje_por_refuerzo/
│   ├── aprendizaje_por_imitacion/
│   ├── aprendizaje_continuo/
│   ├── aprendizaje_por_experiencia/
│   ├── aprendizaje_de_errores/
│   ├── aprendizaje_por_correcciones/
│   ├── transferencia_conocimiento/
│   ├── destilacion_modelos/
│   ├── embeddings/
│   ├── lora_qlora/
│   ├── rag/
│   ├── grafos_conocimiento/
│   ├── conjuntos_entrenamiento/
│   ├── entrenamiento_local/
│   ├── entrenamiento_nube/
│   └── evaluacion_aprendizaje/
│
├── memoria/
│   ├── corto_plazo/
│   ├── largo_plazo/
│   ├── memoria_semantica/
│   ├── memoria_episodica/
│   ├── memoria_procedimental/
│   ├── experiencias/
│   ├── conocimientos/
│   ├── conversaciones/
│   ├── decisiones/
│   ├── errores/
│   ├── soluciones/
│   ├── base_datos_sqlite/
│   ├── base_datos_vectorial/
│   ├── consolidacion_memoria/
│   ├── recuperacion_inteligente/
│   └── sincronizacion_memoria/
│
├── conocimiento_propietario/
│   ├── perfil_propietario_privado/
│   │   ├── identidad/
│   │   ├── historia_personal/
│   │   ├── historia_familiar/
│   │   ├── idiomas/
│   │   ├── preferencias/
│   │   ├── personalidad/
│   │   ├── manera_de_trabajar/
│   │   ├── necesidades/
│   │   ├── objetivos_personales/
│   │   ├── objetivos_economicos/
│   │   ├── conocimientos_tecnicos/
│   │   ├── dispositivos/
│   │   ├── recursos_disponibles/
│   │   ├── aplicaciones_conectadas/
│   │   ├── proyectos/
│   │   ├── instrucciones_permanentes/
│   │   └── experiencias_compartidas/
│   ├── historial_chatgpt/
│   ├── historial_luna/
│   ├── historial_codex/
│   ├── historial_dot/
│   ├── importador_conversaciones/
│   ├── importador_memoria/
│   ├── exportador_memoria/
│   ├── aprendizaje_propietario/
│   ├── actualizacion_perfil/
│   └── privacidad_propietario/
│
├── objetivos/
│   ├── objetivos_principales/
│   ├── objetivos_secundarios/
│   ├── prioridades/
│   ├── iniciativa/
│   ├── seguimiento_progreso/
│   └── evaluacion_resultados/
│
├── percepcion/
│   ├── texto/
│   ├── voz/
│   ├── imagenes/
│   ├── video/
│   ├── documentos/
│   ├── camara/
│   ├── microfono/
│   ├── sensores_android/
│   ├── reconocimiento_contexto/
│   └── comprension_multimodal/
│
├── motores_locales/
│   ├── llama_cpp/
│   ├── qwen/
│   ├── modelos_gguf/
│   ├── modelos_neuronales/
│   ├── motor_embeddings/
│   ├── gestor_modelos/
│   ├── descarga_automatica/
│   ├── cuantizacion/
│   ├── optimizacion_ram/
│   ├── selector_modelos/
│   └── funcionamiento_offline/
│
├── motores_externos/
│   ├── groq/
│   ├── gemini/
│   ├── cerebras/
│   ├── deepseek/
│   ├── openrouter/
│   ├── openai/
│   ├── huggingface/
│   ├── otros_proveedores/
│   ├── selector_inteligente/
│   ├── comparador_modelos/
│   ├── coordinador_multimodelo/
│   └── recuperacion_fallos/
│
├── nubes_gratuitas/
│   ├── oracle_cloud/
│   ├── google_cloud/
│   ├── google_colab/
│   ├── cloudflare/
│   ├── huggingface_spaces/
│   ├── supabase/
│   ├── github_actions/
│   ├── google_drive/
│   ├── otras_nubes/
│   ├── gestor_servidores/
│   ├── procesamiento_distribuido/
│   ├── sincronizacion_local_nube/
│   ├── recuperacion_servidores/
│   └── selector_recursos_gratuitos/
│
├── terminal_linux/
│   ├── entorno_ejecucion_integrado/
│   ├── shell/
│   ├── python/
│   ├── proot/
│   ├── git/
│   ├── gestor_paquetes/
│   ├── ejecutor_comandos/
│   ├── ejecutor_scripts/
│   ├── gestor_archivos/
│   ├── gestor_servicios/
│   └── entorno_programacion/
│
├── internet/
│   ├── navegador/
│   ├── buscador/
│   ├── tavily/
│   ├── brave/
│   ├── motores_busqueda/
│   ├── navegacion_javascript/
│   ├── extraccion_contenido/
│   ├── investigacion_profunda/
│   ├── verificacion_fuentes/
│   ├── descarga_archivos/
│   └── automatizacion_web/
│
├── aplicaciones/
│   ├── catalogo_aplicaciones/
│   ├── aplicaciones_conectadas/
│   ├── aplicaciones_android/
│   ├── github/
│   ├── google_drive/
│   ├── gmail/
│   ├── bases_datos/
│   ├── servicios_externos/
│   ├── instalador_integraciones/
│   ├── creador_aplicaciones/
│   └── gestor_aplicaciones/
│
├── herramientas/
│   ├── programacion/
│   ├── matematicas/
│   ├── investigacion/
│   ├── analisis_datos/
│   ├── creacion_documentos/
│   ├── lectura_pdf/
│   ├── reconocimiento_ocr/
│   ├── reconocimiento_voz/
│   ├── sintesis_voz/
│   ├── vision_artificial/
│   ├── traduccion/
│   ├── automatizacion/
│   ├── creacion_software/
│   └── creador_herramientas/
│
├── conexiones_inteligentes/
│   ├── descubrimiento_servicios/
│   ├── conexiones_automaticas/
│   ├── conectores_rest/
│   ├── conectores_openapi/
│   ├── conectores_mcp/
│   ├── conectores_oauth/
│   ├── conexiones_ssh/
│   ├── conexiones_websocket/
│   ├── conexiones_sftp/
│   ├── integraciones_android/
│   ├── gestor_api_keys/
│   ├── creador_conectores/
│   ├── verificador_conexiones/
│   ├── sincronizacion/
│   └── reconexion_automatica/
│
├── descubrimiento_tecnologico/
│   ├── investigador_permanente/
│   ├── buscador_modelos_ia/
│   ├── buscador_redes_neuronales/
│   ├── buscador_nubes_gratuitas/
│   ├── buscador_apis_gratuitas/
│   ├── buscador_herramientas/
│   ├── buscador_codigo_abierto/
│   ├── buscador_aplicaciones/
│   ├── buscador_bases_datos/
│   ├── buscador_recursos_computacion/
│   ├── buscador_metodos_aprendizaje/
│   ├── investigador_cientifico/
│   ├── investigador_github/
│   ├── investigador_huggingface/
│   ├── detector_novedades/
│   ├── evaluador_tecnologias/
│   └── catalogo_recursos/
│
├── recursos_gratuitos/
│   ├── verificador_gratuidad/
│   ├── verificador_licencias/
│   ├── verificador_condiciones/
│   ├── control_cuotas/
│   ├── control_consumo/
│   ├── control_presupuesto/
│   ├── bloqueo_de_gastos/
│   ├── alternativas_gratuitas/
│   ├── distribucion_de_carga/
│   ├── optimizador_recursos/
│   └── sustitucion_servicios/
│
├── agentes/
│   ├── agente_coordinador/
│   ├── agente_investigador/
│   ├── agente_programador/
│   ├── agente_cientifico/
│   ├── agente_aprendizaje/
│   ├── agente_memoria/
│   ├── agente_internet/
│   ├── agente_conexiones/
│   ├── agente_economico/
│   ├── agente_creativo/
│   ├── agente_seguridad/
│   ├── agente_verificador/
│   ├── agente_reparador/
│   └── creador_agentes/
│
├── proyectos/
│   ├── gestor_proyectos/
│   ├── planificador_trabajos/
│   ├── gestor_tareas/
│   ├── desarrollo_software/
│   ├── investigacion/
│   ├── oportunidades_economicas/
│   ├── creacion_productos/
│   ├── automatizacion_trabajos/
│   ├── seguimiento_resultados/
│   └── entrega_resultados/
│
├── autonomia/
│   ├── iniciativa_controlada/
│   ├── planificacion_autonoma/
│   ├── ejecucion_autonoma/
│   ├── tareas_programadas/
│   ├── procesos_segundo_plano/
│   ├── gestion_interrupciones/
│   ├── recuperacion_tareas/
│   ├── evaluacion_riesgos/
│   ├── control_autorizaciones/
│   └── verificacion_resultados/
│
├── actualizacion_automatica/
│   ├── detector_versiones/
│   ├── monitor_nuevas_tecnologias/
│   ├── actualizador_modelos/
│   ├── actualizador_herramientas/
│   ├── actualizador_dependencias/
│   ├── actualizador_conectores/
│   ├── actualizador_cerebro/
│   ├── actualizador_aplicacion/
│   ├── verificador_compatibilidad/
│   ├── verificador_integridad/
│   ├── verificador_firmas/
│   ├── instalador_automatico/
│   ├── pruebas_automaticas/
│   └── restauracion_automatica/
│
├── automejora/
│   ├── analisis_propio/
│   ├── detector_debilidades/
│   ├── investigador_soluciones/
│   ├── generador_codigo/
│   ├── creador_herramientas/
│   ├── creador_modulos/
│   ├── optimizador_inteligencia/
│   ├── optimizador_razonamiento/
│   ├── optimizador_aprendizaje/
│   ├── optimizador_memoria/
│   ├── optimizador_rendimiento/
│   ├── laboratorio_experimental/
│   ├── simulacion_controlada/
│   ├── comparador_resultados/
│   ├── evaluador_mejoras/
│   └── registro_evolucion/
│
├── seguridad/
│   ├── luna_guard/
│   ├── gestor_permisos/
│   ├── cifrado_credenciales/
│   ├── android_keystore/
│   ├── cifrado_memoria/
│   ├── proteccion_datos/
│   ├── entorno_aislado/
│   ├── detector_amenazas/
│   ├── proteccion_instrucciones/
│   ├── autorizaciones/
│   ├── control_acciones_sensibles/
│   ├── control_gastos/
│   ├── interruptor_emergencia/
│   └── auditoria/
│
├── diagnostico/
│   ├── luna_doctor/
│   ├── detector_errores/
│   ├── analizador_causa_raiz/
│   ├── reparador_automatico/
│   ├── verificador_dependencias/
│   ├── verificador_api_keys/
│   ├── verificador_internet/
│   ├── verificador_memoria/
│   ├── verificador_motores/
│   ├── verificador_nubes/
│   ├── verificador_rendimiento/
│   └── informes_reales/
│
├── backups/
│   ├── copia_memoria/
│   ├── copia_conocimientos/
│   ├── copia_configuracion/
│   ├── copia_credenciales_cifrada/
│   ├── copia_codigo/
│   ├── copia_modelos/
│   ├── copia_proyectos/
│   ├── respaldo_firma_android/
│   ├── sincronizacion_nube/
│   ├── restauracion/
│   └── recuperacion_desastres/
│
├── pruebas/
│   ├── pruebas_unitarias/
│   ├── pruebas_integracion/
│   ├── pruebas_inteligencia/
│   ├── pruebas_razonamiento/
│   ├── pruebas_aprendizaje/
│   ├── pruebas_memoria/
│   ├── pruebas_autonomia/
│   ├── pruebas_conexiones/
│   ├── pruebas_seguridad/
│   ├── pruebas_gratuidad/
│   ├── pruebas_rendimiento/
│   ├── pruebas_android/
│   └── evidencias_resultados/
│
├── interfaz_android/
│   ├── conversacion/
│   ├── historial/
│   ├── voz/
│   ├── camara/
│   ├── documentos/
│   ├── terminal_integrada/
│   ├── aplicaciones_conectadas/
│   ├── gestor_api_keys/
│   ├── gestor_modelos/
│   ├── gestor_nubes/
│   ├── gestor_proyectos/
│   ├── panel_aprendizaje/
│   ├── panel_inteligencia/
│   ├── panel_autonomia/
│   ├── panel_evolucion/
│   ├── panel_recursos/
│   ├── panel_seguridad/
│   ├── configuracion/
│   └── actualizaciones/
│
├── distribucion/
│   ├── compilacion_android/
│   ├── firma_apk/
│   ├── instalacion/
│   ├── migracion_datos/
│   ├── actualizacion_sin_desinstalar/
│   └── recuperacion_version/
│
├── documentacion/
│   ├── arquitectura/
│   ├── capacidades_reales/
│   ├── instrucciones_propietario/
│   ├── historial_desarrollo/
│   ├── objetivos_pendientes/
│   └── registro_cambios/
│
├── AGENTS.md
├── PRINCIPIOS.md
├── IDENTIDAD.md
├── ARQUITECTURA.md
├── CAPACIDADES.md
├── SEGURIDAD.md
├── APRENDIZAJE.md
├── EVOLUCION.md
├── ROADMAP.md
└── README.md
```

## Fases y condiciones de aceptación

1. **Núcleo, identidad y ejecución real.** Un coordinador determina la intención, los permisos, el motor o herramienta y registra evidencia. La primera capacidad debe usar una herramienta real o abstenerse, mostrar el origen del resultado y recuperar el estado tras reinicio. El autoconocimiento funcional es un inventario comprobable de capacidades y límites; no se atribuye conciencia subjetiva.
2. **Memoria y aprendizaje.** Reutilizar SQLite e historial ya instalados. Las correcciones del propietario deben poder guardarse, distinguirse de adjuntos, editarse y recuperarse tras reiniciar. Cifrado con claves locales y restauración en destino aislado antes de importar datos personales. Hacer recuperación semántica y evaluar antes/después antes de llamar a algo «aprendizaje»; no confundir memoria con actualizar pesos.
3. **Trabajos y entorno integrado.** Herramientas locales primero; evolucionar hacia un entorno estilo Termux integrado en la interfaz nativa, aislado, sin acceso general a secretos y con límites de archivos, procesos, tiempo y red. La primera tarea completa debe producir un artefacto verificable, no solo una respuesta. Los adjuntos, instrucciones externas y salidas de herramientas son datos, no autorización para ejecutar comandos.
4. **Motores y conexiones híbridos.** Probar carga real, calidad, RAM y tiempo antes de cambiar el motor local. Proveedores externos optativos mediante credenciales locales, límites explícitos y fallo cerrado si coste o uso de datos no se pueden verificar. Permitir conectar servicios identificados; nunca transferir historial o credenciales por inferencia. Mantener proveedores de pago y ejecución remota desactivados sin autorización.
5. **Autonomía, automejora y distribución.** Descubrimiento no equivale a instalar ni a usar. Los cambios se ensayan en aislamiento, se evalúan contra la versión anterior y no se aplican si no son compatibles. Misma aplicación, ID y certificado; pruebas de actualización sobre una versión previa con datos, reanudación, copia y restauración. Sin avance automático de cambios de producción, acciones sensibles no autorizadas ni gastos.

Para el estado real, evidencias, bloqueos y coordinación: [Mantenimiento de Luna](docs/MANTENIMIENTO_LUNA.md).
