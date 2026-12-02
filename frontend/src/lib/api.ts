import type { DocumentUploadResponse, HealthResponse } from "@/types/document";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export async function checkBackendHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/health`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return response.json() as Promise<HealthResponse>;
}

export async function uploadPdfDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/v1/documents/upload`, {
    method: "POST",
    body: formData,
  });

  const data = (await response.json()) as DocumentUploadResponse | { detail?: string };
  if (!response.ok) {
    const detail = "detail" in data && data.detail ? data.detail : "PDF upload failed.";
    throw new Error(detail);
  }
  return data as DocumentUploadResponse;
}
