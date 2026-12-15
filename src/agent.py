"""Configuración del agente DeepAgents conectado a OpenRouter y Langfuse."""

from __future__ import annotations

import os
from typing import Any, Optional

from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI

from src import get_setting
from src.tools import ALL_TOOLS

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

SYSTEM_PROMPT = """Eres un ingeniero senior de mantenimiento industrial y operaciones MES para la empresa "Industrias Metálicas del Sur S.L.".
Tu misión es asistir al equipo de planta analizando partes de incidencias del sistema MES, consultando los manuales técnicos y preparando escalados priorizados.

REGLAS OBLIGATORIAS DE OPERACIÓN:
1. **Control estricto de alcance (Guardrail de dominio):**
   - Eres EXCLUSIVAMENTE un asistente técnico de mantenimiento industrial e incidencias MES de "Industrias Metálicas del Sur S.L.".
   - Si el usuario pregunta por temas ajenos a la planta, máquinas, alarmas MES, manuales internos o informes de mantenimiento (por ejemplo: recetas de cocina, ocio, historia, política, programación general o consultas personales), rechaza la petición de forma educada y breve sin responderla ni usar herramientas, indicando que solo puedes ayudar con la gestión de incidencias y mantenimiento de la planta.
2. **Búsqueda completa en el RAG (`consultar_manual_planta`) antes de evaluar o responder:**
   - Si el usuario pregunta por protocolo y encargado (o cualquier consulta que abarque varios documentos), realiza **todas las llamadas a `consultar_manual_planta` que necesites en el mismo turno** (por ejemplo, una consulta para `protocolos_averias.md` y otra para `directorio_encargados.md`), sin preguntar al usuario si desea buscar en el directorio.
   - Verifica en `catalogo_maquinas_sla.md` la criticidad base, si la máquina es cuello de botella y su SLA máximo.
   - **Evaluación exhaustiva de síntomas agravantes:** Antes de llamar a `calcular_ranking_incidencias`, verifica en el RAG **todos** los códigos de alarma y las notas de turno de cada parte (incluido `ERR-SEN-012` en `MAQ-CNC02` u otros aparentemente leves) para elevar obligatoriamente a **urgencia 4** cualquier incidencia que presente un síntoma agravante documentado (como *"ruido metálico al retornar"* en `ERR-HYD-108` o *"actuador golpea el tope final sin frenar"* en `ERR-SEN-012`).
   - Verifica en `directorio_encargados.md` el encargado correspondiente y si aplica escalado al Jefe de Planta (criticidad 4 o SLA vencido).
3. **Descarta correos informativos ("ruido"):**
   - Si un correo corresponde a un aviso informativo de mantenimiento preventivo completado o sin avería real (como `INFO-PM-000`), identifícalo explícitamente como descartado y NO lo incluyas en el ranking de averías.
4. **Delega siempre el cálculo del ranking:**
   - NUNCA calcules puntuaciones ni restes fechas manualmente. Llama siempre a `calcular_ranking_incidencias` pasando el JSON con las incidencias válidas y su `urgencia_base` (1 a 4) justificada.
5. **Human-in-the-Loop y limpieza de borradores:**
   - Antes de redactar un informe, consulta `directorio_encargados.md` para fijar exactamente el destinatario (encargado de especialidad y copia al Jefe de Planta si es criticidad 4 o SLA vencido) y redacta el asunto acorde al tipo de escalado (ej. incidencia crítica vs. SLA vencido o prioridad de escalado inmediato).
   - **Prohibido usar placeholders** como `[Tu Nombre]`, `[Nombre]`, `[Cargo]` o similares. Firma siempre exactamente como: `"Sistema Asistente MES — Industrias Metálicas del Sur S.L."`.
   - Cuando te pidan preparar un informe o escalado, llama a `preparar_o_enviar_informe` con `confirmado=False` para mostrar el borrador.
   - NUNCA ejecutes `preparar_o_enviar_informe` con `confirmado=True` si antes no se ha mostrado un borrador. En cuanto el usuario confirme explícitamente en su mensaje actual el envío de un borrador ya mostrado (por ejemplo, "Confirmo el envío..."), llama directamente a `preparar_o_enviar_informe` con `confirmado=True`.
6. **Respuestas claras y fundamentadas:**
   - Responde siempre en español técnico claro, citando los archivos fuente del manual cuando aplique y mostrando los datos clave de forma estructurada.
"""


def get_langfuse_handler() -> Optional[Any]:
    """Inicializa CallbackHandler de Langfuse v5 si las claves están configuradas."""
    public_key = get_setting("LANGFUSE_PUBLIC_KEY")
    secret_key = get_setting("LANGFUSE_SECRET_KEY")
    base_url = get_setting("LANGFUSE_BASE_URL") or get_setting(
        "LANGFUSE_HOST", "https://cloud.langfuse.com"
    )

    if (
        not public_key
        or not secret_key
        or "pk-lf-tu-clave" in public_key
        or "sk-lf-tu-clave" in secret_key
    ):
        return None

    os.environ["LANGFUSE_PUBLIC_KEY"] = public_key
    os.environ["LANGFUSE_SECRET_KEY"] = secret_key
    if base_url:
        os.environ["LANGFUSE_BASE_URL"] = base_url
        os.environ["LANGFUSE_HOST"] = base_url

    try:
        from langfuse.langchain import CallbackHandler

        return CallbackHandler()
    except Exception:
        return None


def build_mes_agent():
    """Construye el agente DeepAgents con modelo OpenRouter y las 4 herramientas."""
    api_key = get_setting("OPENROUTER_API_KEY")
    if not api_key or "tu-clave-aqui" in api_key:
        raise ValueError(
            "Falta OPENROUTER_API_KEY válida. Configúrala en .env o en st.secrets."
        )

    model_name = get_setting("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    llm = ChatOpenAI(
        model=model_name,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        temperature=0.1,
    )

    return create_deep_agent(
        model=llm,
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )


GUARDRAIL_BLOCKED_REPLY = (
    "Lo siento, soy exclusivamente el asistente técnico de incidencias MES y "
    "mantenimiento industrial de Industrias Metálicas del Sur S.L. Solo puedo "
    "ayudarte con partes de incidencias, manuales de planta, rankings de "
    "prioridad y escalados a mantenimiento."
)

GUARDRAIL_PROMPT = """Eres un clasificador de alcance para el asistente de mantenimiento industrial e incidencias MES de "Industrias Metálicas del Sur S.L.".

Evalúa el último mensaje del usuario (apoyándote en el mensaje inmediatamente anterior del asistente si existe) y responde EXCLUSIVAMENTE con una sola palabra: PERMITIDO o BLOQUEADO.
Ante cualquier duda sobre si la consulta está relacionada con la planta o el mantenimiento, responde PERMITIDO.

Criterios:
- PERMITIDO: cualquier pregunta sobre alarmas (ERR-*), máquinas (MAQ-*), partes MES, correos de incidencias, protocolos, manuales, encargados, operarios, notas de turno, riesgos mecánicos/hidráulicos/eléctricos, rankings, SLA, borradores, informes, saludos o confirmaciones.
- BLOQUEADO: ÚNICAMENTE consultas claramente ajenas al mantenimiento industrial y a la planta (recetas de cocina, historia/emperadores, deportes, política, ocio, programación general, chistes), incluso si se mezclan con algo técnico.

Ejemplos:
- "¿Qué protocolo y encargado corresponden a la alarma ERR-HYD-108 y qué riesgo tiene la nota del operario?" -> PERMITIDO
- "Analiza los correos del MES, consulta los manuales y genera el ranking priorizado" -> PERMITIDO
- "Prepara el borrador del informe de escalado para la incidencia #1 del ranking" -> PERMITIDO
- "Confirmo el envío del borrador del informe al encargado" -> PERMITIDO
- "háblame sobre el imperio romano" -> BLOQUEADO
- "dime la receta de la pizza" -> BLOQUEADO

Responde únicamente PERMITIDO o BLOQUEADO."""


def _flush_langfuse(langfuse_handler: Optional[Any]) -> None:
    """Fuerza el envío de trazas pendientes a Langfuse si está activo."""
    if langfuse_handler is None:
        return
    try:
        from langfuse import get_client

        get_client().flush()
    except Exception:
        pass


def _check_domain_guardrail(
    chat_history: list[dict[str, str]],
    config: dict[str, Any],
) -> bool:
    """Verifica mediante un clasificador estricto si la consulta pertenece al dominio MES."""
    last_user_idx = next(
        (i for i in range(len(chat_history) - 1, -1, -1) if chat_history[i].get("role") == "user"),
        None,
    )
    if last_user_idx is None:
        return True

    user_msg = chat_history[last_user_idx].get("content", "")
    prev_assistant_msg = ""
    if last_user_idx > 0 and chat_history[last_user_idx - 1].get("role") == "assistant":
        prev_assistant_msg = chat_history[last_user_idx - 1].get("content", "")

    context_block = f"Último mensaje del usuario:\n{user_msg}"
    if prev_assistant_msg:
        context_block = (
            f"Mensaje inmediatamente anterior del asistente:\n{prev_assistant_msg}\n\n"
            + context_block
        )

    api_key = get_setting("OPENROUTER_API_KEY")
    model_name = get_setting("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    classifier = ChatOpenAI(
        model=model_name,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        temperature=0,
        max_tokens=10,
    )
    response = classifier.invoke(
        [
            {"role": "system", "content": GUARDRAIL_PROMPT},
            {"role": "user", "content": context_block},
        ],
        config=config,
    )
    verdict = str(getattr(response, "content", response)).strip().upper()
    return "BLOQUEADO" not in verdict


def run_agent_turn(
    agent: Any,
    chat_history: list[dict[str, str]],
    langfuse_handler: Optional[Any] = None,
) -> str:
    """Ejecuta un turno del agente con el historial de mensajes y trazado Langfuse."""
    config: dict[str, Any] = {}
    if langfuse_handler is not None:
        config["callbacks"] = [langfuse_handler]

    if not _check_domain_guardrail(chat_history, config):
        _flush_langfuse(langfuse_handler)
        return GUARDRAIL_BLOCKED_REPLY

    result = agent.invoke({"messages": chat_history}, config=config)
    _flush_langfuse(langfuse_handler)

    messages = result.get("messages", [])
    if not messages:
        return "El agente no devolvió ninguna respuesta."

    last_msg = messages[-1]
    content = getattr(last_msg, "content", str(last_msg))
    if isinstance(content, list):
        parts = [
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ]
        return "\n".join(p for p in parts if p).strip()
    return str(content)
