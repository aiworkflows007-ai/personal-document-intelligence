"use client";

import { DragEvent, FormEvent, useEffect, useState } from "react";

import { API_BASE_URL, checkBackendHealth, uploadPdfDocument } from "@/lib/api";
import type { ChatMessage, DocumentUploadResponse } from "@/types/document";

interface UploadStatusState {
  kind: "info" | "ok" | "err";
  message: string;
}

const INITIAL_MESSAGE: ChatMessage = {
  id: "welcome",
  sender: "bot",
  text:
    "Welcome to Personal Document Intelligence (PDI).\n\n" +
    "Upload a PDF on the left to extract its pages via FastAPI + PyMuPDF.\n" +
    "Note: Full semantic RAG (Chunking, EmbeddingGemma, ChromaDB, Qwen3 4B) will be connected in Milestones 2–4. Until then, asking a question searches the extracted pages of your selected document and shows matching page citations.",
};

export default function HomePage() {
  const [apiStatus, setApiStatus] = useState<{ state: "checking" | "ok" | "err"; label: string }>({
    state: "checking",
    label: "Checking API...",
  });
  const [documents, setDocuments] = useState<DocumentUploadResponse[]>([]);
  const [activeDocId, setActiveDocId] = useState<string | null>(null);
  const [uploadStatus, setUploadStatus] = useState<UploadStatusState | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([INITIAL_MESSAGE]);
  const [query, setQuery] = useState("");

  useEffect(() => {
    let cancelled = false;
    checkBackendHealth()
      .then((health) => {
        if (!cancelled) {
          setApiStatus({ state: "ok", label: `API Online (v${health.version})` });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setApiStatus({ state: "err", label: "API Offline" });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const activeDoc = documents.find((doc) => doc.document_id === activeDocId) ?? null;

  function appendMessage(sender: "user" | "bot", text: string, citations?: string[]) {
    setMessages((prev) => [
      ...prev,
      { id: `${Date.now()}-${Math.random().toString(16).slice(2)}`, sender, text, citations },
    ]);
  }

  async function handleFileUpload(file: File | undefined) {
    if (!file) return;
    setUploadStatus({ kind: "info", message: `Uploading "${file.name}"...` });

    try {
      const uploaded = await uploadPdfDocument(file);
      setDocuments((prev) => [uploaded, ...prev]);
      setActiveDocId(uploaded.document_id);
      setUploadStatus({
        kind: "ok",
        message: `Extracted ${uploaded.total_pages} page(s) from "${uploaded.filename}".`,
      });
      appendMessage(
        "bot",
        `Uploaded "${uploaded.filename}" (${uploaded.total_pages} page(s)). You can now ask a question to inspect matching passages from its extracted text.`,
        [`${uploaded.filename} (${uploaded.total_pages} pages)`]
      );
    } catch (err) {
      const message = err instanceof Error ? err.message : "Upload failed.";
      setUploadStatus({ kind: "err", message });
    }
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setIsDragging(false);
    handleFileUpload(event.dataTransfer.files[0]);
  }

  function handleChatSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;

    appendMessage("user", trimmed);
    setQuery("");

    if (!activeDoc) {
      appendMessage(
        "bot",
        "Please upload a PDF document on the left first so I have extracted pages to search."
      );
      return;
    }

    const terms = trimmed
      .toLowerCase()
      .split(/\s+/)
      .filter((term) => term.length > 2);

    const scored = activeDoc.pages
      .map((page) => {
        const lower = page.text.toLowerCase();
        const hits = terms.reduce((acc, term) => acc + (lower.includes(term) ? 1 : 0), 0);
        return { ...page, hits };
      })
      .filter((page) => page.hits > 0)
      .sort((a, b) => b.hits - a.hits);

    if (scored.length === 0) {
      appendMessage(
        "bot",
        `[M1 Keyword Preview] No exact keyword matches were found in "${activeDoc.filename}". Semantic vector search (Milestones 2–4) will handle paraphrased questions.`,
        [activeDoc.filename]
      );
      return;
    }

    const topPages = scored.slice(0, 2);
    const summary = topPages
      .map((p) => `Page ${p.page_number}: ${p.text.slice(0, 320)}${p.text.length > 320 ? "..." : ""}`)
      .join("\n\n");

    appendMessage(
      "bot",
      `[M1 Keyword Preview — RAG LLM wired in M4]\n\n${summary}`,
      topPages.map((p) => `${activeDoc.filename} · Page ${p.page_number}`)
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <h1>Personal Document Intelligence</h1>
          <span className="badge">Next.js · M1 Preview</span>
        </div>
        <div className="topbar-right">
          <div className="status-pill">
            <span className={`dot ${apiStatus.state === "ok" ? "ok" : apiStatus.state === "err" ? "err" : ""}`} />
            <span>{apiStatus.label}</span>
          </div>
          <a className="docs-link" href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">
            API Docs
          </a>
        </div>
      </header>

      <main className="workspace">
        <aside className="sidebar">
          <div className="section-title">1. Upload PDF Document</div>
          <label
            className={`dropzone ${isDragging ? "dragover" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <p>Drop a PDF here or click to choose</p>
            <small>Extracts text via PyMuPDF (max 25 MiB)</small>
            <input
              className="hidden-input"
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => {
                handleFileUpload(e.target.files?.[0]);
                e.target.value = "";
              }}
            />
          </label>

          {uploadStatus && (
            <div className={`upload-status ${uploadStatus.kind}`}>{uploadStatus.message}</div>
          )}

          <div className="section-title">2. Uploaded Documents</div>
          <div className="doc-list">
            {documents.length === 0 ? (
              <div className="empty-hint">No documents uploaded in this session yet.</div>
            ) : (
              documents.map((doc) => (
                <button
                  key={doc.document_id}
                  type="button"
                  className={`doc-card ${doc.document_id === activeDocId ? "active" : ""}`}
                  onClick={() => setActiveDocId(doc.document_id)}
                >
                  <div className="name">{doc.filename}</div>
                  <div className="meta">
                    {doc.total_pages} page(s) · {(doc.file_size_bytes / 1024).toFixed(1)} KB
                  </div>
                </button>
              ))
            )}
          </div>

          {activeDoc && (
            <div className="page-preview">
              <div className="section-title">Extracted Pages</div>
              {activeDoc.pages.map((page) => (
                <div key={page.page_number} className="page-box">
                  <strong>Page {page.page_number}</strong>
                  {page.text || "(No extractable text on this page)"}
                </div>
              ))}
            </div>
          )}
        </aside>

        <section className="chat-area">
          <div className="chat-messages">
            {messages.map((msg) => (
              <div key={msg.id} className={`msg ${msg.sender}`}>
                {msg.text}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="citations">
                    {msg.citations.map((cite) => (
                      <span key={cite} className="cite-pill">
                        {cite}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form className="chat-input-bar" onSubmit={handleChatSubmit}>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a question about your uploaded PDF..."
            />
            <button type="submit">Send</button>
          </form>
        </section>
      </main>
    </div>
  );
}
