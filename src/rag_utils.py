from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

ROOT_DIR = Path(__file__).resolve().parent.parent
KB_DIR = ROOT_DIR / "kb"
VECTOR_STORE_DIR = ROOT_DIR / "vector_store"


def load_env() -> None:
    load_dotenv(ROOT_DIR / ".env")


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_embeddings() -> OpenAIEmbeddings:
    require_env("OPENAI_API_KEY")
    model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    return OpenAIEmbeddings(model=model)


def get_llm() -> ChatOpenAI:
    require_env("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return ChatOpenAI(model=model, temperature=0.2)


def load_knowledge_documents() -> list[Document]:
    documents: list[Document] = []
    for path in sorted(KB_DIR.glob("**/*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8")
        documents.append(
            Document(
                page_content=text,
                metadata={"source": str(path.relative_to(ROOT_DIR))},
            )
        )
    return documents


def load_vector_store() -> FAISS:
    if not VECTOR_STORE_DIR.exists():
        raise RuntimeError(
            "Vector store not found. Please run `python src/build_vector_store.py` first."
        )
    return FAISS.load_local(
        str(VECTOR_STORE_DIR),
        get_embeddings(),
        allow_dangerous_deserialization=True,
    )


def add_line_numbers(code: str) -> str:
    lines = code.splitlines()
    width = max(2, len(str(len(lines))))
    return "\n".join(f"{idx:>{width}}| {line}" for idx, line in enumerate(lines, start=1))


def format_retrieved_docs(docs: Iterable[Document]) -> str:
    blocks = []
    for i, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "unknown")
        blocks.append(f"[Knowledge #{i} | {source}]\n{doc.page_content}")
    return "\n\n".join(blocks)
