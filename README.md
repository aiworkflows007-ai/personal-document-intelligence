# Personal Document Intelligence (PDI)

A local-first Personal Document Intelligence system for ingesting personal documents, indexing their contents into a local vector store, and querying them with grounded retrieval-augmented generation (RAG) powered by Ollama.

## Objectives

- **Privacy-First Local Execution:** Keep all document parsing, embeddings, vector storage, and LLM inference running locally on user hardware without sending private files to external APIs.
- **Structured Document Ingestion:** Extract clean text and page/section metadata from uploaded documents (such as PDFs), split content into retrieval-friendly chunks, and persist embeddings locally.
- **Accurate Semantic Retrieval & Q&A:** Retrieve relevant passages with source citations and synthesize grounded answers using local models served via Ollama (`http://127.0.0.1:11434`).
- **Modular Full-Stack Architecture:** Separate API routing, business services, ingestion, retrieval, and frontend UI for clean testing and incremental milestones.

## Architecture

```
personal-document-intelligence/
├── backend/
│   ├── app/
│   │   ├── core/        # Configuration, settings, logging, and shared constants
│   │   ├── ingestion/   # Document parsing, text extraction, and chunking pipelines
│   │   ├── retrieval/   # Embedding generation, ChromaDB indexing, and vector search
│   │   ├── services/    # Orchestration logic (RAG workflow, Ollama client integration)
│   │   └── routes/      # FastAPI HTTP endpoints (upload, query, health, documents)
│   ├── data/
│   │   ├── uploads/     # Locally stored uploaded documents (gitignored)
│   │   └── chroma_db/   # Persistent ChromaDB vector store files (gitignored)
│   └── tests/           # Unit and integration tests
├── frontend/            # Web UI (Node.js 22 / Next.js or React)
└── docs/                # Architecture notes, API specs, and milestone docs
```

### Runtime Stack (Target Local Configuration)

- **Python Runtime:** Python 3.12 (project-local `.venv/` managed via `uv`)
- **Backend API:** FastAPI (planned on port `8000`)
- **Document Parsing & Vector Store:** PyMuPDF + ChromaDB (planned)
- **Local LLM & Embeddings:** Ollama at `http://127.0.0.1:11434` (e.g., `qwen3:4b` for generation, `embeddinggemma:latest` / `qwen3-embedding:0.6b` for embeddings)
- **Frontend:** Node.js 22 (planned on port `3000`)
