# Agente de Incidencias MES — Industrias Metálicas del Sur S.L.

Asistente empresarial basado en agentes de IA (**LangChain DeepAgents**) diseñado para analizar partes de incidencias de un sistema MES, consultar manuales técnicos mediante **RAG (FAISS)**, calcular un ranking de prioridad de forma determinista en Python y gestionar el escalado a mantenimiento con confirmación humana (*Human-in-the-Loop*) y trazabilidad en **Langfuse**.

## Enlaces de entrega

- **Memoria técnica del proyecto:** [MEMORIA_PROYECTO.md](./MEMORIA_PROYECTO.md)
- **Aplicación desplegada (Streamlit Community Cloud):** [Abrir aplicación](https://agente-incidencias-mes.streamlit.app/)
- **Vídeo de demostración:** [Ver vídeo](https://docs.google.com/videos/d/1sLs-ariiNX1Q7gxq_FUg6ss3EWtUdQgmS6wAxRDqdZI/play?usp=sharing)
- **Trazas públicas en Langfuse:**
  1. [Lectura de partes MES, cruce con RAG y cálculo de ranking](https://cloud.langfuse.com/project/cmxnewtzk0c43ad0eddonw3ns/traces/188b7965f97b1cb9e682476de61557de?observation=0e3e37b31fc9a5bf)
  2. [Consulta de protocolo de avería (ERR-HYD-108) y directorio de encargados](https://cloud.langfuse.com/project/cmxnewtzk0c43ad0eddonw3ns/traces/4c885e4fac457df44a1b3fa1b67b5175?observation=b8aec0df36867edb)
  3. [Flujo Human-in-the-Loop: borrador y confirmación de escalado](https://cloud.langfuse.com/project/cmxnewtzk0c43ad0eddonw3ns/traces/e72a2f356fd25a98b0e11dd3a3c4152c?observation=a822055be460f65b)
  4. [Bloqueo de consulta fuera de dominio (Input Guardrail)](https://cloud.langfuse.com/project/cmxnewtzk0c43ad0eddonw3ns/traces/76689ec0bcfd35431559e0b8daff8dcd?observation=beca9a0870f909a3)

## Funcionalidades principales

- **Filtrado y análisis semántico (PLN + RAG):** Lee los partes pendientes del MES, descarta avisos informativos que no son averías (`INFO-PM-000`) y cruza los códigos de alarma y las notas de turno del operario con los manuales de `docs_planta/` para detectar síntomas agravantes y el encargado correspondiente.
- **Priorización determinista:** Delega el cálculo de antigüedad y la fórmula de puntuación `score = (urgencia_base * 25) + (horas_abierta * 1.5)` a una herramienta Python, evitando errores aritméticos del LLM y guardando el resultado en `data/ranking_incidencias.json` (exportable a `.csv` desde la interfaz).
- **Control humano (*Human-in-the-Loop*):** Ningún informe se envía ni registra de forma automática. El agente genera primero un borrador (`confirmado=False`) y solo ejecuta el envío por Gmail SMTP (o *fallback* en `data/informes_enviados.json`) tras aprobación explícita del usuario.
- **Guardrail de dominio:** Clasificador previo a la ejecución del agente que bloquea consultas ajenas al mantenimiento industrial y a la planta antes de invocar herramientas.
- **Simulador MES en vivo:** Permite inspeccionar la bandeja de entrada e inyectar nuevos partes de incidencia desde la interfaz para comprobar la reclasificación en directo.

## Estructura del proyecto

```text
agente-incidencias-mes/
├── app.py                          # Interfaz Streamlit (chat, simulador MES, ranking y descarga CSV)
├── requirements.txt                # Dependencias Python
├── .env.example                    # Plantilla de variables de entorno
├── .gitignore
├── README.md
├── MEMORIA_PROYECTO.md             # Memoria técnica y justificación académica (criterios 3a, 3d y 3g)
├── docs_planta/                    # Documentación técnica indexada en FAISS
│   ├── catalogo_maquinas_sla.md
│   ├── protocolos_averias.md
│   └── directorio_encargados.md
├── data/
│   ├── correos_mes_prueba.json     # Dataset de partes de incidencia del MES
│   ├── ranking_incidencias.json    # Ranking generado dinámicamente
│   └── informes_enviados.json      # Registro de escalados aprobados
└── src/
    ├── __init__.py                 # Carga unificada de .env y st.secrets
    ├── rag.py                      # Índice FAISS + embeddings remotos vía OpenRouter
    ├── tools.py                    # 4 herramientas tipadas (lectura MES, RAG, ranking e informes)
    └── agent.py                    # Input Guardrail, DeepAgents y trazado con Langfuse
```

## Ejecución en local

Requisitos: **Python 3.12** y una clave de API de OpenRouter.

```bash
git clone https://github.com/Alfonso4Mateo/agente-incidencias-mes.git
cd agente-incidencias-mes
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Configura en `.env` tu `OPENROUTER_API_KEY` y tus claves de **Langfuse** (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`). Las credenciales de Gmail SMTP (`GMAIL_USER`, `GMAIL_APP_PASSWORD`) son opcionales; si se omiten, el envío aprobado se registra automáticamente en `data/informes_enviados.json`.

Arranque de la interfaz:

```bash
streamlit run app.py
```

## Despliegue en Streamlit Community Cloud

La aplicación está configurada para ejecutarse en **Streamlit Community Cloud** con **Python 3.12**, utilizando exclusivamente embeddings remotos (`openai/text-embedding-3-small` vía OpenRouter) para mantener un consumo reducido de memoria RAM.

Variables requeridas en `Settings -> Secrets` (formato TOML):

```toml
OPENROUTER_API_KEY = "sk-or-v1-..."
OPENROUTER_MODEL = "openai/gpt-4o-mini"
OPENROUTER_EMBEDDING_MODEL = "openai/text-embedding-3-small"

LANGFUSE_SECRET_KEY = "sk-lf-..."
LANGFUSE_PUBLIC_KEY = "pk-lf-..."
LANGFUSE_BASE_URL = "https://cloud.langfuse.com"
```