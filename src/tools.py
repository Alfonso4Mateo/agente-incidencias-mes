"""Herramientas tipadas para el agente de incidencias MES."""

from __future__ import annotations

import json
import smtplib
from datetime import datetime
from email.message import EmailMessage
from typing import Any

from langchain_core.tools import tool

from src import DATA_DIR, get_setting
from src.rag import query_plant_manuals

CORREOS_PATH = DATA_DIR / "correos_mes_prueba.json"
RANKING_PATH = DATA_DIR / "ranking_incidencias.json"
INFORMES_PATH = DATA_DIR / "informes_enviados.json"


DEFAULT_REFERENCE_DATETIME = "2026-12-10T18:25:00"


def _get_reference_datetime() -> datetime:
    """Obtiene una fecha/hora de referencia coherente con correos_mes_prueba.json."""
    ref = get_setting("MES_REFERENCE_DATETIME", DEFAULT_REFERENCE_DATETIME)
    return datetime.fromisoformat(ref)


@tool
def leer_correos_incidencias(solo_pendientes: bool = True) -> str:
    """Lee los partes e informes generados por el sistema MES desde data/correos_mes_prueba.json.

    Args:
        solo_pendientes: Si es True, devuelve únicamente los correos con resuelta=False.

    Returns:
        JSON formateado con la lista de partes del MES.
    """
    if not CORREOS_PATH.exists():
        return json.dumps(
            {"error": f"No se encontró el archivo {CORREOS_PATH}"},
            ensure_ascii=False,
        )

    correos: list[dict[str, Any]] = json.loads(
        CORREOS_PATH.read_text(encoding="utf-8")
    )
    if solo_pendientes:
        correos = [c for c in correos if not c.get("resuelta", False)]

    return json.dumps(correos, ensure_ascii=False, indent=2)


@tool
def consultar_manual_planta(consulta: str) -> str:
    """Consulta mediante RAG (FAISS) los manuales técnicos de la planta en docs_planta/.

    Úsala siempre para verificar criticidad de máquinas, SLA máximo, síntomas agravantes
    de códigos de alarma en notas de turno, protocolos de mantenimiento y encargados de escalado.

    Args:
        consulta: Pregunta o términos de búsqueda (código de máquina, código de alarma, síntoma o especialidad).

    Returns:
        Fragmentos relevantes de los manuales indicando el archivo fuente.
    """
    try:
        return query_plant_manuals(consulta)
    except Exception as exc:
        return f"Error al consultar el índice RAG de manuales: {exc}"


@tool
def calcular_ranking_incidencias(incidencias_evaluadas_json: str) -> str:
    """Calcula de forma determinista el ranking priorizado de incidencias y lo guarda en disco.

    El modelo NO debe hacer cálculos matemáticos ni restas de fechas por su cuenta; debe
    delegar siempre en esta herramienta pasando una lista JSON válida.

    Cada objeto del JSON debe incluir:
    - id (str): identificador del parte MES.
    - maquina (str): código de máquina (ej. MAQ-PR04).
    - urgencia_base (int): nivel de urgencia evaluado de 1 a 4 tras consultar los manuales.
    - fecha_hora (str): fecha ISO 8601 del parte (ej. "2026-12-10T16:25:00").
    - motivo_tecnico (str): justificación técnica breve de la urgencia asignada.

    Fórmula aplicada: score = (urgencia_base * 25) + (horas_abierta * 1.5).

    Args:
        incidencias_evaluadas_json: Cadena JSON con la lista de incidencias evaluadas (excluyendo avisos informativos que no son averías).

    Returns:
        Tabla ordenada de mayor a menor prioridad y confirmación de guardado en data/ranking_incidencias.json.
    """
    try:
        items = json.loads(incidencias_evaluadas_json)
        if not isinstance(items, list) or not items:
            return "Error: incidencias_evaluadas_json debe ser una lista JSON no vacía."
    except json.JSONDecodeError as exc:
        return f"Error al parsear JSON de incidencias: {exc}"

    ahora = _get_reference_datetime()
    ranking: list[dict[str, Any]] = []

    for item in items:
        try:
            inc_id = str(item["id"])
            maquina = str(item["maquina"])
            urgencia = int(item["urgencia_base"])
            if urgencia < 1 or urgencia > 4:
                return f"Error en {inc_id}: urgencia_base debe estar entre 1 y 4."
            fecha_dt = datetime.fromisoformat(str(item["fecha_hora"]))
            horas_abierta = max(0.0, (ahora - fecha_dt).total_seconds() / 3600.0)
            score = (urgencia * 25) + (horas_abierta * 1.5)

            ranking.append(
                {
                    "id": inc_id,
                    "maquina": maquina,
                    "urgencia_base": urgencia,
                    "fecha_hora": str(item["fecha_hora"]),
                    "horas_abierta": round(horas_abierta, 2),
                    "score": round(score, 2),
                    "motivo_tecnico": str(item.get("motivo_tecnico", "")),
                }
            )
        except (KeyError, ValueError, TypeError) as exc:
            return f"Error en formato de incidencia {item}: {exc}"

    ranking.sort(key=lambda x: x["score"], reverse=True)
    for pos, row in enumerate(ranking, start=1):
        row["prioridad"] = pos

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RANKING_PATH.write_text(
        json.dumps(ranking, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        f"Ranking calculado (referencia: {ahora.isoformat(timespec='minutes')}) y guardado en data/ranking_incidencias.json:\n",
        "| # | ID | Máquina | Urgencia | Horas abierta | Score | Motivo técnico |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for r in ranking:
        lines.append(
            f"| {r['prioridad']} | {r['id']} | {r['maquina']} | {r['urgencia_base']} | "
            f"{r['horas_abierta']:.2f} h | {r['score']:.2f} | {r['motivo_tecnico']} |"
        )
    return "\n".join(lines)


@tool
def preparar_o_enviar_informe(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    confirmado: bool = False,
) -> str:
    """Prepara un borrador de correo de escalado o lo envía tras confirmación humana explícita.

    Args:
        destinatario: Dirección de correo del encargado (y jefe de planta si aplica).
        asunto: Asunto del correo electrónico.
        cuerpo: Contenido técnico completo del informe de escalado.
        confirmado: Debe ser False para mostrar el borrador y pedir aprobación. Solo True cuando el usuario haya confirmado explícitamente el envío en un turno previo.

    Returns:
        Borrador formateado para aprobación o confirmación del envío / guardado local.
    """
    if not confirmado:
        return (
            "BORRADOR PENDIENTE DE CONFIRMACIÓN HUMANA (NO ENVIADO):\n"
            f"- **Para:** {destinatario}\n"
            f"- **Asunto:** {asunto}\n\n"
            f"**Cuerpo del mensaje:**\n{cuerpo}\n\n"
            "Por favor, confirma explícitamente si deseas que proceda con el envío de este correo."
        )

    gmail_user = get_setting("GMAIL_USER")
    gmail_pass = get_setting("GMAIL_APP_PASSWORD")
    smtp_configured = bool(
        gmail_user
        and gmail_pass
        and "tu_correo@" not in gmail_user
        and "xxxx" not in gmail_pass
    )

    registro: dict[str, Any] = {
        "fecha_envio": datetime.now().isoformat(timespec="seconds"),
        "destinatario": destinatario,
        "asunto": asunto,
        "cuerpo": cuerpo,
        "canal": "",
    }

    if smtp_configured:
        try:
            msg = EmailMessage()
            msg["From"] = gmail_user
            msg["To"] = destinatario
            msg["Subject"] = asunto
            msg.set_content(cuerpo)

            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
                server.starttls()
                server.login(gmail_user, gmail_pass)
                server.send_message(msg)

            registro["canal"] = "gmail_smtp"
            _append_sent_report(registro)
            return (
                f"Correo enviado correctamente vía Gmail SMTP a `{destinatario}` "
                f"y registrado en `data/informes_enviados.json`."
            )
        except Exception as exc:
            registro["canal"] = f"fallback_local_por_error_smtp: {exc}"
            _append_sent_report(registro)
            return (
                f"No se pudo enviar vía SMTP ({exc}). Se ha realizado fallback guardando "
                "el informe aprobado en `data/informes_enviados.json`."
            )

    registro["canal"] = "fallback_local_sin_credenciales_smtp"
    _append_sent_report(registro)
    return (
        "Credenciales SMTP (`GMAIL_USER` / `GMAIL_APP_PASSWORD`) no configuradas. "
        f"Se ha ejecutado el fallback guardando el informe aprobado para `{destinatario}` "
        "en `data/informes_enviados.json`."
    )


def _append_sent_report(registro: dict[str, Any]) -> None:
    """Añade un registro de informe aprobado a data/informes_enviados.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    historial: list[dict[str, Any]] = []
    if INFORMES_PATH.exists():
        try:
            contenido = json.loads(INFORMES_PATH.read_text(encoding="utf-8"))
            if isinstance(contenido, list):
                historial = contenido
        except json.JSONDecodeError:
            historial = []

    historial.append(registro)
    INFORMES_PATH.write_text(
        json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8"
    )


ALL_TOOLS = [
    leer_correos_incidencias,
    consultar_manual_planta,
    calcular_ranking_incidencias,
    preparar_o_enviar_informe,
]
