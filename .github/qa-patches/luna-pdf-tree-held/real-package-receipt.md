# HELD — cierre exacto del lector PDF, 31 dic. 2026

No publicar/instalar. Fuente base exacta del gate 7de0adf33b501b8a8bf51bf1a247b42616709013:
- pdf_parent_qa.py SHA256 3ec61dd4e63748b21e5cd0eba31e0d8c7ec51207374d4f9a092e35b5a61588e0.
- pdf_child_qa.py SHA256 521a4a9620da902fb061b8e4e9baa3caf7382c6985efbd5c5be483424dcc87d5.
- pdf_binding_qa.py SHA256 5f9e948b2f39cb934693d77c2cb53f7e00498943e920c14f7e0c76711a2ffaac.
- adaptive_lifecycle_seal_qa.py SHA256 a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce, sin cambiar.

Aplicar `pdf-parent-child-binding-closure.patch` SHA256 8da248b24e93481fcb7e39f8085314bec0479e6bf63450194ba4a9e7213443fc a esos tres archivos de base (incluye la corrección padre de 7aec31ba; no aplicar ambas). Candidatos:
- padre 0e712be56cdb6cd4f2b28db96cf4c961c9a60b387431f0ca34929b28f21879d7
- hijo eefbe91b4bdc51490e0f716d9f9dc1d8fcf799a8336613bd5a3ef52cefddf873
- binding 85cbc019b4ed791382a63499ca849c6bdbfb7d0398aa16b8297794281ec1ed7f.
El MAP_PIN y PACKAGE_PIN se conservan; el padre y binding fijan los nuevos bytes. El workflow histórico 7de0adf3 verifica los pins viejos: no modificar ni sumar el gate 1291. Una futura integración dirigida debe verificar los nuevos pins y la entrega sin cambiar el mapa de producto.

El archivo público upstream 6493d403ae9dd12acd2b45b794346c5f29123aa0 ya no estaba en espacio temporal; se recuperó exactamente la misma tarball, 10.451.084 bytes SHA256 3c70a72a3c7c932671ad1fbdc702b100cf08394e403ae48bbf5dfa10577faba1, extraída con `extract_pdf_source_qa.py` original. 62 archivos, manifest pin 9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1, **sin sustitución**. El lector padre/hijo candidato ejecutado con PDF sintético real devolvió PRICE 87 EUR, una página no parcial, RSS reportado 64772KiB. Hijo base aceptó directorio extra vacío 0700 con subdir; candidato lo rechazó en source/package closure; padre nuevo lo rechazó antes de crear staging. Parent nuevo rechazó pin del hijo viejo. Retirada sólo de los directorios sintéticos generados y lectura final PASS. Binding descriptor real con g.directory/read_at admite nuevos hashes, rechaza viejo binding y mutación de bytes para ambos, conserva map/package. No se ejecutó código propietario, no se reejecutó banco amplio ni se acreditó bind de servicio completo, Android/ARM/Redmi o seguridad ante carreras mismo UID.

Reproducción host: colocar copias exactas de padre/hijo/binding originales, fixture y lifecycle de 7de0adf3 en carpeta de ensayo junto a los tres candidatos aplicados (nombres parent-candidate.py/child-candidate.py/binding-candidate.py), y extraer tarball autenticada a `exact/`. Ejecutar desde esa carpeta con Python -I -S -B, cargando `check-real-closure.py` con sys.path local explícito y `check-binding-pins.py` con __file__ de fixture; scripts no usan red ni dueño. Conservar exacta procedencia. Pendiente gate dirigido nativo y aplicación completa; 0 euros.
