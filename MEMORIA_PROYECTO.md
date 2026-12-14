# Memoria del Proyecto: `agente-incidencias-mes`

**Empresa ficticia:** Industrias Metálicas del Sur S.L.
**Caso de uso:** Opción A — Clasificación, priorización y escalado de partes de incidencias procedentes de un sistema MES.

---

## 1. Descripción de la empresa y del problema

**Industrias Metálicas del Sur S.L.** es una planta de fabricación metálica organizada en tres líneas principales de producción (Mecanizado, Estampación/Soldadura y Tratamientos Térmicos), que integra maquinaria crítica como prensas hidráulicas, tornos CNC, robots de soldadura y hornos industriales.

El sistema **MES (Manufacturing Execution System)** genera continuamente alertas y partes de incidencia por correo electrónico. Sin embargo, el equipo de mantenimiento y jefatura de planta se enfrenta a cuatro problemas operativos clave:

1. **Sobrecarga y ruido informativo:** Llegan avisos informativos de mantenimiento preventivo completado mezclados con paradas críticas reales.
2. **Notas de turno no estructuradas:** Los códigos de alarma del MES (por ejemplo, `ERR-SEN-012` o `ERR-HYD-108`) no siempre reflejan la gravedad real por sí solos; la clave suele estar en la nota escrita en lenguaje natural por el operario (ej. *"ruido metálico al retornar"* o *"el actuador golpea el tope final sin frenar"*).
3. **Olvido de incidencias de envejecimiento lento:** Averías aparentemente leves o en equipos auxiliares quedan relegadas durante días hasta superar su SLA máximo.
4. **Riesgo de errores en cálculos y comunicaciones:** Calcular manualmente puntuaciones de prioridad o enviar correos de escalado sin supervisión puede generar falsas alarmas o retrasos críticos.

---

## 2. Uso del PLN: LLM + RAG frente a lógica determinista

El diseño del sistema separa estrictamente las tareas donde el **Procesamiento del Lenguaje Natural (PLN)** aporta valor diferencial de aquellas que deben resolverse mediante **código Python determinista**:

### Qué hace el LLM + RAG (`src/agent.py` + `src/rag.py`)
- **Comprensión de texto no estructurado:** Lee el asunto, el cuerpo y las notas de turno del operario en `data/correos_mes_prueba.json`.
- **Filtrado semántico de ruido:** Distingue entre una avería real y un aviso informativo (`INFO-PM-000`), descartando este último del ranking operativo.
- **Cruce contextual con manuales (RAG sobre `docs_planta/`):** Consulta `catalogo_maquinas_sla.md`, `protocolos_averias.md` y `directorio_encargados.md` mediante búsqueda vectorial en FAISS para detectar si una máquina es cuello de botella, si la nota del operario coincide con un síntoma agravante que eleva la urgencia a Nivel 4 y qué especialista debe recibir el escalado.
- **Redacción ejecutiva:** Genera borradores técnicos claros y accionables con los pasos iniciales de mantenimiento.

### Qué se delega a lógica determinista en Python (`src/tools.py`)
- **Cálculo de antigüedad y puntuación:** El LLM **nunca** resta fechas ni calcula fórmulas matemáticas. La herramienta `calcular_ranking_incidencias` recibe la `urgencia_base` evaluada (1–4) y la `fecha_hora` ISO, calcula de forma exacta `horas_abierta` respecto a la hora actual (o de referencia) y aplica:
  $$\text{score} = (\text{urgencia\_base} \times 25) + (\text{horas\_abierta} \times 1.5)$$
- **Ordenación y persistencia:** Ordena el ranking de mayor a menor `score` y lo persiste de manera fiable en `data/ranking_incidencias.json`.
- **Control de envío SMTP / Fallback:** La ejecución del envío real mediante `smtplib` (o su registro en `data/informes_enviados.json`) está encapsulada en código determinista y bloqueada tras la bandera `confirmado=True`.

### Resumen de herramientas y fuentes de datos

| Herramienta | Fuente de datos | Acción | ¿Usa PLN? |
| :--- | :--- | :--- | :---: |
| `leer_correos_incidencias` | `data/correos_mes_prueba.json` | Lectura y filtrado de partes pendientes del MES | No (determinista) |
| `consultar_manual_planta` | `docs_planta/*.md` (índice FAISS) | Búsqueda semántica (RAG) de SLA, protocolos y encargados | Sí (embeddings + RAG) |
| `calcular_ranking_incidencias` | JSON evaluado -> `data/ranking_incidencias.json` | Cálculo exacto de horas abiertas, `score`, ordenación y guardado | No (determinista) |
| `preparar_o_enviar_informe` | Parámetros -> SMTP / `data/informes_enviados.json` | Borrador (*Human-in-the-Loop*) y envío tras confirmación | No (determinista) |

> **Nota sobre modelos de decisión:** En un entorno productivo de alto volumen, el descarte inicial de correos informativos (`INFO-PM-000`) o una pre-clasificación rápida de prioridad podría delegarse a un **modelo de decisión** supervisado (devolviendo probabilidades por clase a un coste computacional muy inferior antes de invocar al LLM). En este prototipo, el agente LLM asume dicha clasificación junto con la lectura de las notas de turno para unificar el flujo sobre los 7 partes de prueba.

---

## 3. Valor del PLN en correos MES y decisiones humanas (Human-in-the-Loop)

### Por qué es útil el PLN en este escenario
Los partes de un MES combinan campos semiestructurados (código de máquina, alarma, marca temporal) con observaciones humanas libres escritas bajo presión en planta. Un sistema de reglas rígidas basado únicamente en el código de alarma fallaría al tratar `ERR-SEN-012` como leve cuando la nota indica riesgo mecánico grave. El PLN con RAG permite interpretar la intención y gravedad del síntoma descrito en español y cruzarlo al instante con la documentación técnica de la planta.

### Decisiones que quedan siempre en manos humanas
1. **Aprobación del envío de correos de escalado:** El agente prepara el borrador (`confirmado=False`), pero **nunca** envía un correo ni registra un escalado oficial sin confirmación explícita del usuario en un turno posterior.
2. **Cierre definitivo de partes en el MES:** El agente clasifica, prioriza y notifica, pero la verificación física de la reparación y el cierre de la orden (`resuelta: true`) corresponden exclusivamente al técnico o responsable humano.

---

## 4. Diagrama de arquitectura

```mermaid
graph TD
    U[Usuario / Responsable de Planta] -->|Consulta o confirmación| ST[Interfaz Streamlit app.py]
    ST -->|Historial y callbacks| AG[Agente DeepAgents src/agent.py]
    AG -->|Chat Completions| OR[OpenRouter API LLM]
    AG -->|Trazas, spans y tokens| LF[Langfuse Observabilidad]

    AG -->|Tool 1| T1[leer_correos_incidencias]
    T1 --> J1[(data/correos_mes_prueba.json)]

    AG -->|Tool 2| T2[consultar_manual_planta]
    T2 --> RAG[Motor RAG FAISS src/rag.py]
    RAG -->|Embeddings API| ORE[OpenRouter text-embedding-3-small]
    RAG --> MD[(docs_planta/*.md)]

    AG -->|Tool 3| T3[calcular_ranking_incidencias]
    T3 -->|Fórmula determinista| J2[(data/ranking_incidencias.json)]
    J2 -->|Tabla actualizada| ST

    AG -->|Tool 4| T4[preparar_o_enviar_informe]
    T4 -->|confirmado=False| DRAFT[Borrador para revisión humana]
    T4 -->|confirmado=True con credenciales| SMTP[Gmail SMTP STARTTLS :587]
    T4 -->|confirmado=True sin SMTP / registro| J3[(data/informes_enviados.json)]
```

---

## 5. Detalles técnicos

- **Lenguaje:** Python 3.11+
- **Framework de agente:** `deepagents` (`create_deep_agent`) sobre ecosistema LangChain/LangGraph.
- **LLM y Embeddings vía OpenRouter:**
  - Modelo de chat configurable por `OPENROUTER_MODEL` (por defecto `openai/gpt-4o-mini`).
  - Embeddings remotos `openai/text-embedding-3-small` mediante `OpenAIEmbeddings` apuntando a `https://openrouter.ai/api/v1`, evitando cargar modelos locales de `sentence-transformers` para mantener bajo el consumo de memoria en Streamlit Community Cloud.
- **Motor RAG:** `faiss-cpu` con fragmentación `RecursiveCharacterTextSplitter` sobre los tres manuales Markdown de `docs_planta/`.
- **Observabilidad:** `langfuse` con `from langfuse.langchain import CallbackHandler` pasando el handler en `config={"callbacks": [...]}` en cada invocación del agente.
- **Despliegue:** Preparado para **Streamlit Community Cloud** mediante `@st.cache_resource` y lectura transparente de variables tanto desde `.env` (`python-dotenv`) como desde `st.secrets`.

---

## 6. Control de riesgos, límites y evolución a producción

| Riesgo | Mitigación actual | Evolución a producción |
| :--- | :--- | :--- |
| **Cálculos erróneos** (fechas, SLA o puntuaciones) | **Python determinista** en `calcular_ranking_incidencias` (`src/tools.py`); el LLM nunca realiza restas temporales ni fórmulas matemáticas. | Conexión directa a la base de datos de órdenes de trabajo (GMAO/ERP) y métricas OEE en tiempo real. |
| **Envíos sin supervisión** (escalados erróneos o prematuros) | **Human-in-the-Loop (HITL):** `preparar_o_enviar_informe` exige `confirmado=False` para borrador y aprobación explícita en turno posterior (`confirmado=True`). | Flujo de aprobación multiusuario con auditoría de cambios y registro de confirmaciones en servidor. |
| **Consultas fuera de dominio** (uso indebido del asistente) | **Guardrail de alcance:** la regla 6 del `SYSTEM_PROMPT` (`src/agent.py`) restringe el agente al mantenimiento MES y rechaza peticiones ajenas sin invocar herramientas. | Clasificador previo de intención y políticas de moderación a nivel de pasarela API. |
| **Alucinaciones sobre protocolos** o encargados | **RAG con citación de fuente:** `consultar_manual_planta` recupera fragmentos reales de `docs_planta/*.md` vía FAISS y obliga a citar el documento origen. | Pipeline automático de re-indexación al actualizar manuales y evaluación continua de fidelidad en Langfuse. |

### Próximos pasos hacia producción
- **Conexión IMAP real:** Sustituir la lectura simulada de `data/correos_mes_prueba.json` por un conector IMAP/Graph API que ingiera correos reales del buzón MES de planta y marque los partes procesados.
- **Modelos de decisión:** Incorporar un clasificador supervisado ligero previo al LLM para descartar automáticamente avisos informativos (`INFO-PM-000`) y pre-etiquetar severidad a bajo coste computacional.
