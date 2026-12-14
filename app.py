"""Interfaz web en Streamlit para el asistente agente-incidencias-mes."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src import DATA_DIR, get_setting
from src.agent import build_mes_agent, get_langfuse_handler, run_agent_turn
from src.rag import build_vectorstore

RANKING_PATH = DATA_DIR / "ranking_incidencias.json"
INFORMES_PATH = DATA_DIR / "informes_enviados.json"

QUICK_PROMPTS = [
    (
        "1. Analizar correos y generar ranking",
        "Analiza los correos del MES, consulta los manuales y genera el ranking priorizado",
    ),
    (
        "2. Consultar protocolo ERR-HYD-108",
        "¿Qué protocolo y encargado corresponden a la alarma ERR-HYD-108 y qué riesgo tiene la nota del operario?",
    ),
    (
        "3. Preparar borrador de escalado (#1)",
        "Prepara el borrador del informe de escalado para la incidencia #1 del ranking",
    ),
    (
        "4. Confirmar envío del informe",
        "Confirmo el envío del borrador del informe al encargado",
    ),
]


@st.cache_resource(show_spinner="Inicializando índice FAISS y agente DeepAgents...")
def init_rag_and_agent():
    """Inicializa una sola vez el índice vectorial FAISS y el agente."""
    vectorstore = build_vectorstore()
    agent = build_mes_agent()
    return vectorstore, agent


def load_json_records(path: Path) -> list[dict]:
    """Carga una lista de registros JSON si el archivo existe y es válido."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def check_connections_status() -> dict[str, tuple[bool, str]]:
    """Comprueba el estado de las integraciones externas."""
    or_key = get_setting("OPENROUTER_API_KEY") or ""
    or_ok = bool(or_key and "tu-clave-aqui" not in or_key)
    or_model = get_setting("OPENROUTER_MODEL", "openai/gpt-4o-mini")

    lf_pub = get_setting("LANGFUSE_PUBLIC_KEY") or ""
    lf_sec = get_setting("LANGFUSE_SECRET_KEY") or ""
    lf_ok = bool(
        lf_pub
        and lf_sec
        and "pk-lf-tu-clave" not in lf_pub
        and "sk-lf-tu-clave" not in lf_sec
    )

    gmail_user = get_setting("GMAIL_USER") or ""
    gmail_pass = get_setting("GMAIL_APP_PASSWORD") or ""
    smtp_ok = bool(
        gmail_user
        and gmail_pass
        and "tu_correo@" not in gmail_user
        and "xxxx" not in gmail_pass
    )

    return {
        "OpenRouter": (or_ok, f"Modelo: `{or_model}`" if or_ok else "Falta OPENROUTER_API_KEY"),
        "Langfuse": (lf_ok, "Trazado activo" if lf_ok else "Sin claves (opcional)"),
        "Gmail SMTP": (
            smtp_ok,
            f"Configurado ({gmail_user})" if smtp_ok else "Fallback a JSON local",
        ),
    }


def main() -> None:
    st.set_page_config(
        page_title="Agente Incidencias MES | IMS S.L.",
        page_icon="🏭",
        layout="wide",
    )

    st.title("🏭 Asistente de Incidencias MES — Industrias Metálicas del Sur S.L.")
    st.caption(
        "Clasificación inteligente con PLN + RAG (FAISS), priorización determinista y escalado con confirmación humana."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None

    status = check_connections_status()

    # Intentar inicializar RAG + Agente
    agent = None
    init_error: str | None = None
    if status["OpenRouter"][0]:
        try:
            _, agent = init_rag_and_agent()
        except Exception as exc:
            init_error = str(exc)
    else:
        init_error = (
            "Configura `OPENROUTER_API_KEY` en `.env` o en `st.secrets` para activar el agente y los embeddings."
        )

    # Sidebar: pruebas rápidas, ranking y estado de conexiones
    with st.sidebar:
        st.header("⚡ Pruebas rápidas")
        for label, prompt_text in QUICK_PROMPTS:
            if st.button(label, use_container_width=True):
                st.session_state.pending_prompt = prompt_text

        if st.button("🗑️ Limpiar conversación", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

        st.divider()
        st.header("🔌 Estado de conexiones")
        for service, (ok, detail) in status.items():
            icon = "🟢" if ok else "🟡"
            st.markdown(f"{icon} **{service}:** {detail}")

        st.divider()
        st.header("📊 Ranking actual (MES)")
        ranking_data = load_json_records(RANKING_PATH)
        if ranking_data:
            df_ranking = pd.DataFrame(ranking_data)
            cols = [
                c
                for c in ["prioridad", "id", "maquina", "urgencia_base", "horas_abierta", "score"]
                if c in df_ranking.columns
            ]
            st.dataframe(
                df_ranking[cols] if cols else df_ranking,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Aún no se ha generado el ranking. Ejecuta el botón 1 para calcularlo.")

        sent_data = load_json_records(INFORMES_PATH)
        if sent_data:
            st.caption(f"📨 Informes aprobados registrados: {len(sent_data)}")

    # Zona principal: chat conversacional
    if init_error:
        st.warning(init_error)

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Escribe una consulta sobre los partes del MES...")
    if st.session_state.pending_prompt:
        user_input = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            if agent is None:
                reply = (
                    "No puedo procesar la petición porque el agente no está inicializado: "
                    f"{init_error}"
                )
                st.error(reply)
            else:
                with st.spinner("Analizando partes MES y consultando manuales..."):
                    try:
                        handler = get_langfuse_handler()
                        reply = run_agent_turn(
                            agent=agent,
                            chat_history=st.session_state.messages,
                            langfuse_handler=handler,
                        )
                    except Exception as exc:
                        reply = f"Error al ejecutar el agente: {exc}"
                st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()


if __name__ == "__main__":
    main()
