"""Paquete principal del asistente agente-incidencias-mes."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = BASE_DIR / "docs_planta"


def load_environment() -> None:
    """Carga variables de entorno desde .env si existe."""
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)


def get_setting(key: str, default: str | None = None) -> str | None:
    """Obtiene una variable desde os.environ o st.secrets (Streamlit Cloud)."""
    load_environment()
    value = os.getenv(key)
    if value:
        return value

    try:
        import streamlit as st

        if key in st.secrets:
            secret_val = st.secrets[key]
            if secret_val is not None:
                os.environ.setdefault(key, str(secret_val))
                return str(secret_val)
    except Exception:
        pass

    return default
