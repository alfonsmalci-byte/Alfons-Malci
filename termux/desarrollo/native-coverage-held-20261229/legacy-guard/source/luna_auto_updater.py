"""Compatibilidad histórica; el propietario controla las mutaciones de claves."""
import os

ENV_PATH = os.path.expanduser('~/luna/.env')


def cargar_env():
    raise RuntimeError("Ruta heredada deshabilitada; utilizar configuración autorizada.")


def probar_y_limpiar_keys():
    """Compatibilidad: autenticación de lectura, nunca generar pings facturables."""
    from pathlib import Path
    from gestor_keys_luna import leer_env, validar_todas
    resultados = validar_todas(leer_env(Path(ENV_PATH)))
    return {nombre.upper(): resultados[nombre].utilizable
            for nombre in ("groq", "gemini", "openrouter", "cerebras")}


def agregar_nueva_key(proveedor, nueva_clave):
    raise RuntimeError("Ruta heredada deshabilitada; utilizar configuración autorizada.")


if __name__ == "__main__":
    res = probar_y_limpiar_keys()
    print("--- ESTADO DE PROVEEDORES ---")
    for k, v in res.items():
        print(f"{k}: {'🟢 Autenticación comprobada (no generación)' if v else '⚠️ Autenticación no comprobada o no disponible'}")
