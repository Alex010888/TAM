# -*- coding: utf-8 -*-
"""Punto de entrada WSGI / desarrollo."""
import atexit
import os
import sys

# Quitar --ngrok del argv antes de que otros módulos lean sys.argv (p. ej. herramientas de test).
_PY_NGROK_FLAG = "--ngrok" in sys.argv
if _PY_NGROK_FLAG:
    sys.argv = [a for a in sys.argv if a != "--ngrok"]

_ROOT = os.path.dirname(os.path.abspath(__file__))
_ENV_PATH = os.path.join(_ROOT, ".env")

from dotenv import load_dotenv

# Cargar siempre .env desde la carpeta de este script (no desde el cwd), para que funcione desde cualquier directorio.
load_dotenv(_ENV_PATH, override=False)
load_dotenv()  # por si hay variables solo en cwd (opcional)

from app import create_app

app = create_app()

_NGROK_URL_FILE = os.path.join(_ROOT, "ngrok_public_url.txt")


def _log_ngrok(msg: str) -> None:
    """Stderr sin buffer: se ve bien en PowerShell / Cursor aunque stdout vaya al logger."""
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def _iniciar_ngrok(puerto: int) -> str:
    """Túnel HTTPS público vía ngrok (requiere NGROK_AUTHTOKEN)."""
    from pyngrok import ngrok

    token = (os.environ.get("NGROK_AUTHTOKEN") or "").strip()
    if not token:
        env_ok = os.path.isfile(_ENV_PATH)
        raise RuntimeError(
            "Falta la variable NGROK_AUTHTOKEN.\n"
            f"  • Archivo esperado: {_ENV_PATH}\n"
            f"  • ¿Existe ese archivo? {env_ok}\n"
            "  • Dentro debe haber una línea exactamente así (sin comillas):\n"
            "      NGROK_AUTHTOKEN=su_token_aqui\n"
            "  • Token: https://dashboard.ngrok.com/get-started/your-authtoken\n"
            "  • En Windows, si el archivo se llama .env.txt, renómbralo a .env (ver extensiones en el Explorador)."
        )

    ngrok.set_auth_token(token)
    tunel = ngrok.connect(puerto, bind_tls=True)
    atexit.register(_cerrar_ngrok)

    url = (tunel.public_url or "").strip()
    if not url:
        lista = ngrok.get_tunnels()
        for t in lista:
            if t.public_url and str(t.public_url).lower().startswith("https"):
                url = t.public_url.strip()
                break
        if not url and lista:
            url = (lista[0].public_url or "").strip()

    if not url:
        raise RuntimeError(
            "Ngrok arrancó pero no se obtuvo public_url. Revise la versión del agente ngrok y el token."
        )

    try:
        with open(_NGROK_URL_FILE, "w", encoding="utf-8") as fh:
            fh.write(url + "\n")
    except OSError:
        pass

    banner = (
        "\n"
        + "=" * 64
        + "\n  TÚNEL NGROK (HTTPS)\n  "
        + url
        + "\n  (también guardado en: ngrok_public_url.txt)\n"
        + "=" * 64
        + "\n"
    )
    _log_ngrok(banner)
    print(banner, flush=True)
    return url


def _cerrar_ngrok() -> None:
    from pyngrok import ngrok

    ngrok.kill()
    try:
        if os.path.isfile(_NGROK_URL_FILE):
            os.remove(_NGROK_URL_FILE)
    except OSError:
        pass


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", "5000"))
    usar_ngrok = _PY_NGROK_FLAG or os.environ.get("USE_NGROK", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )

    kwargs = {"host": "0.0.0.0", "port": puerto, "debug": True}

    if usar_ngrok:
        kwargs["use_reloader"] = False
        try:
            _iniciar_ngrok(puerto)
        except Exception as e:
            _log_ngrok(f"[ngrok] Error: {e}")
            raise

    app.run(**kwargs)
