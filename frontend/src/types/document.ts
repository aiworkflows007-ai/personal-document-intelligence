export interface HealthResponse {
  status: "ok";
  app_name: string;
  version: string;
}

export interface PageText {
  page_number: number;
  text: string;
}

export interface DocumentUploadResponse {
  document_id: string;
  filename: string;
  stored_filename: string;
  file_size_bytes: number;
  total_pages: number;
  pages: PageText[];
  status: "success";
}

export interface ChatMessage {
  id: string;
  sender: "user" | "bot";
  text: string;
  citations?: string[];
}
