"""Interfaces históricas; la continuidad remota requiere un destino verificado."""
import os
from pathlib import Path


def sincronizar_nube():
    """No enviar .env ni iniciar procesos externos desde esta ruta antigua."""
    return False


def respuesta_inteligente(prompt, tipo="texto"):
    """Compatibilidad histórica: delega solo al motor único y protegido."""
    from telegram_luna import MotorIA, LunaError
    from gestor_keys_luna import leer_env
    try:
        # Antes dotenv cargaba al importar con override=False. Mantener la
        # precedencia sin cambiar el entorno global ni cargar en la importación.
        entorno = leer_env(Path.home() / "luna" / ".env")
        entorno.update(os.environ)
        texto, proveedor, _ = MotorIA(entorno).responder(
            [{"role": "user", "content": str(prompt)}])
        return texto, proveedor.upper()
    except (LunaError, OSError, UnicodeError):
        return "❌ Motor no disponible en las rutas autorizadas sin gasto.", "NINGUNO"
