from __future__ import annotations

from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from rag_utils import VECTOR_STORE_DIR, get_embeddings, load_env, load_knowledge_documents
except ModuleNotFoundError as exc:
    if exc.name != "rag_utils":
        raise
    from src.rag_utils import (
        VECTOR_STORE_DIR,
        get_embeddings,
        load_env,
        load_knowledge_documents,
    )


def main() -> None:
    load_env()
    raw_docs = load_knowledge_documents()
    if not raw_docs:
        raise RuntimeError("No knowledge files found under ./kb")

    print(f"Loaded {len(raw_docs)} knowledge files")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n- ", "\n\n", "\n", " "],
    )
    split_docs = splitter.split_documents(raw_docs)
    print(f"Split into {len(split_docs)} chunks")

    vector_store = FAISS.from_documents(split_docs, embedding=get_embeddings())
    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(VECTOR_STORE_DIR))
    print(f"Saved vector store to {VECTOR_STORE_DIR}")


if __name__ == "__main__":
    main()
