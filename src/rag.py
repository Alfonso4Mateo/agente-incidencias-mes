"""Módulo RAG con FAISS y embeddings vía OpenRouter (sin modelos locales)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src import DOCS_DIR, get_setting

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
_VECTORSTORE_CACHE: Optional[FAISS] = None


def _get_embeddings() -> OpenAIEmbeddings:
    """Inicializa embeddings remotos usando la API de OpenRouter."""
    api_key = get_setting("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError(
            "Falta OPENROUTER_API_KEY. Configúrala en .env o en st.secrets."
        )
    embedding_model = get_setting(
        "OPENROUTER_EMBEDDING_MODEL", "openai/text-embedding-3-small"
    )
    return OpenAIEmbeddings(
        model=embedding_model,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        check_embedding_ctx_length=False,
    )


def _load_markdown_documents(docs_dir: Path = DOCS_DIR) -> list[Document]:
    """Lee todos los archivos Markdown de la carpeta docs_planta/."""
    if not docs_dir.exists():
        raise FileNotFoundError(f"No existe el directorio de manuales: {docs_dir}")

    documents: list[Document] = []
    for md_file in sorted(docs_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        documents.append(
            Document(
                page_content=content,
                metadata={"source": md_file.name},
            )
        )

    if not documents:
        raise ValueError(f"No se encontraron archivos .md en {docs_dir}")
    return documents


def build_vectorstore(
    docs_dir: Path = DOCS_DIR, force_rebuild: bool = False
) -> FAISS:
    """Construye o reutiliza el índice FAISS en memoria a partir de docs_planta/."""
    global _VECTORSTORE_CACHE
    if _VECTORSTORE_CACHE is not None and not force_rebuild:
        return _VECTORSTORE_CACHE

    raw_docs = _load_markdown_documents(docs_dir)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=750,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n---", "\n\n", "\n", " "],
    )
    chunks = splitter.split_documents(raw_docs)
    embeddings = _get_embeddings()
    _VECTORSTORE_CACHE = FAISS.from_documents(chunks, embeddings)
    return _VECTORSTORE_CACHE


def query_plant_manuals(consulta: str, k: int = 4) -> str:
    """Busca fragmentos relevantes en los manuales de planta y cita su archivo fuente."""
    vectorstore = build_vectorstore()
    results = vectorstore.similarity_search_with_score(consulta, k=k)
    if not results:
        return "No se encontraron fragmentos relevantes en los manuales de planta."

    formatted_chunks: list[str] = []
    for idx, (doc, score) in enumerate(results, start=1):
        source = doc.metadata.get("source", "desconocido")
        formatted_chunks.append(
            f"[Fragmento {idx} | Fuente: {source} | Distancia: {score:.4f}]\n{doc.page_content.strip()}"
        )
    return "\n\n---\n\n".join(formatted_chunks)
