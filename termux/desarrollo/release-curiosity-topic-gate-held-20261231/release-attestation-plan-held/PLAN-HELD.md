# Cierre de procedencia pública, no activado

Preparación del futuro cierre de producción P1. No es firma de APK, firma
humana de Luna, publicación ni autorización del propietario. No se toca
la identidad SSH/age ni el certificado original Android.

- Fuentes públicas exactas en un commit A; manifiesto ordenado de ruta,
  tamaño, SHA-256 y modo. El generador lee objetos del commit, no el árbol
  de trabajo, sin importar archivos privados, y usa ZIP_STORED fijo.
- Prueba local real sobre cuatro fuentes públicas previamente leídas
  (commit Git desechable local; no es el commit de release): mismo ZIP
  27924 bytes SHA d7d2133345ec90376f3c99460d11729549e56201747f5f6d8b4f9b7c9f6b08eb
  al repetir y cambiar árbol de trabajo. Siete rechazos: hash, tamaño,
  modo, ruta privada, traversal, duplicado, commit ausente. No contiene
  fichero privado sintético.
- Commit B futuro, descendiente del A revisado, contiene manifiesto y
  workflow exactos. Aprobar hash de manifiesto, artefacto, commit A,
  commit B y workflow. Verificador independiente comprueba identidad
  del repositorio y propietario, certificado OIDC de workflow B,
  source-ref, source-digest B, signer-digest B, runner GitHub-hosted,
  raíces y hash de artefacto; ZIP incluye manifiesto que liga A.
- La plantilla está fuera de .github/workflows, job if false, hashes
  inválidos. Requiere aprobación explícita para activar OIDC y
  attestations:write y generar la prueba pública inmutable. No genera
  artifact upload ni registro de almacenamiento ni publicación a registry.
  El repositorio es público; verificar políticas y alcance antes de activar.
  Fuente oficial: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
  y https://docs.github.com/en/billing/concepts/product-billing/github-actions .
- No usar este plan para firmar candidata QA ni retirar el guard sintético.
  Primero termina el scope de producción, preservación/rollback, aprobación
  de distribución y verificación real ARM/Redmi. La atestación sólo
  certifica procedencia del artefacto exacto, nunca su calidad funcional.
