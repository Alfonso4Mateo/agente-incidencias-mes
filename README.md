# 🏭 `agente-incidencias-mes`

Asistente empresarial basado en agentes de IA (**LangChain DeepAgents**) para la clasificación, priorización determinista y escalado con confirmación humana (*Human-in-the-Loop*) de partes de incidencias procedentes de un sistema MES en **Industrias Metálicas del Sur S.L.**

---

## 📌 Enlaces de entrega

> Completa estos enlaces tras realizar el despliegue y las pruebas finales:

- **URL de la aplicación desplegada (Streamlit Community Cloud):** `[PEGAR_URL_STREAMLIT_APP_AQUÍ]`
- **URL del vídeo de demostración:** `[PEGAR_URL_VIDEO_DEMO_AQUÍ]`
- **URLs de trazas públicas en Langfuse (mínimo 3):**
  1. Traza 1 (Lectura MES + RAG + Ranking): `[PEGAR_URL_TRAZA_LANGFUSE_1_AQUÍ]`
  2. Traza 2 (Consulta de protocolo y nota agravante): `[PEGAR_URL_TRAZA_LANGFUSE_2_AQUÍ]`
  3. Traza 3 (Borrador y confirmación de escalado): `[PEGAR_URL_TRAZA_LANGFUSE_3_AQUÍ]`

---

## 🧱 Estructura del proyecto

```text
agente-incidencias-mes/
├── app.py                          # Interfaz Streamlit (chat + sidebar + ranking)
├── requirements.txt                # Dependencias Python
├── .env.example                    # Plantilla de variables de entorno
├── .gitignore
├── README.md
├── MEMORIA_PROYECTO.md             # Memoria técnica y académica del proyecto
├── docs_planta/                    # Base de conocimiento indexada en FAISS
│   ├── catalogo_maquinas_sla.md
│   ├── protocolos_averias.md
│   └── directorio_encargados.md
├── data/
│   ├── correos_mes_prueba.json     # 7 partes realistas del sistema MES
│   ├── ranking_incidencias.json    # Generado/actualizado dinámicamente
│   └── informes_enviados.json      # Registro de envíos aprobados (SMTP o fallback)
└── src/
    ├── __init__.py                 # Carga unificada de .env y st.secrets
    ├── rag.py                      # Indexación FAISS + OpenAIEmbeddings (OpenRouter)
    ├── tools.py                    # 4 herramientas tipadas (incl. ranking determinista)
    └── agent.py                    # Agente DeepAgents + Langfuse CallbackHandler
```

---

## 🚀 Ejecución en local

1. **Clonar o situarse en la carpeta del proyecto:**
   ```bash
   cd agente-incidencias-mes
   ```

2. **Crear y activar entorno virtual (Python 3.11+):**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   ```
   Edita `.env` y añade al menos `OPENROUTER_API_KEY`. Opcionalmente añade las claves de **Langfuse** (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`) y de **Gmail SMTP** (`GMAIL_USER`, `GMAIL_APP_PASSWORD`). Si no configuras SMTP, el envío aprobado hará *fallback* automático guardando el informe en `data/informes_enviados.json`.

5. **Arrancar la aplicación Streamlit:**
   ```bash
   streamlit run app.py
   ```

---

## ☁️ Despliegue en Streamlit Community Cloud

1. Sube el repositorio a GitHub (asegurándote de que `.env` y `.streamlit/secrets.toml` no se suben gracias a `.gitignore`).
2. Entra en [share.streamlit.io](https://share.streamlit.io/) y crea una nueva app apuntando al archivo principal `agente-incidencias-mes/app.py` (o `app.py` si el repositorio tiene esa raíz).
3. En **Advanced settings -> Secrets**, añade tus credenciales en formato TOML:
   ```toml
   OPENROUTER_API_KEY = "sk-or-v1-..."
   OPENROUTER_MODEL = "openai/gpt-4o-mini"
   OPENROUTER_EMBEDDING_MODEL = "openai/text-embedding-3-small"

   LANGFUSE_PUBLIC_KEY = "pk-lf-..."
   LANGFUSE_SECRET_KEY = "sk-lf-..."
   LANGFUSE_BASE_URL = "https://cloud.langfuse.com"

   # Opcional para envío real de correos:
   GMAIL_USER = "tu_correo@gmail.com"
   GMAIL_APP_PASSWORD = "xxxx xxxx xxxx xxxx"
   ```
4. El proyecto utiliza exclusivamente embeddings remotos vía OpenRouter (`openai/text-embedding-3-small`), evitando modelos locales pesados como `sentence-transformers` para mantenerse dentro de los límites de RAM de Streamlit Community Cloud.
