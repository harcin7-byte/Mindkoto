
const API_URL = process.env.NEXT_PUBLIC_API_URL;

export interface SourceResponse {
  success: boolean;
  source_id: string;
  source_type?: "pdf" | "youtube" | "youtube_transcript";
  filename?: string;
  video_title?: string;
  status: string;
  total_pages?: number;
  extracted_pages?: number;
  total_chunks: number;
  stored_chunks: number;
  message: string;
}

export type UploadResponse = SourceResponse;

export interface GenerateResponse {
  success: boolean;
  source_id: string;
  status: string;
  language?: string;
  retrieved_chunks: number;
  outputs: {
    explained_notes: Record<string, unknown>;
    flowcharts_and_diagrams: Record<string, unknown>;
    flashcards: Array<Record<string, unknown>>;
    quick_revision_sheet: Record<string, unknown>;
    important_topics_and_quick_test: Record<string, unknown>;
  };
  message: string;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      error?.detail || `Request failed with status ${response.status}`
    );
  }

  return response.json() as Promise<T>;
}

export async function uploadPDF(file: File): Promise<UploadResponse> {
  if (!API_URL) {
    throw new Error("API URL is missing. Check frontend/.env.local");
  }

  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_URL}/api/v1/sources/ingest`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<UploadResponse>(response);
}

export async function processYouTube(url: string): Promise<SourceResponse> {
  if (!API_URL) {
    throw new Error("API URL is missing. Check frontend/.env.local");
  }
  const response = await fetch(`${API_URL}/api/v1/sources/youtube`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return handleResponse<SourceResponse>(response);
}

export async function processTranscript(
  url: string,
  transcript: string
): Promise<SourceResponse> {
  if (!API_URL) {
    throw new Error("API URL is missing. Check frontend/.env.local");
  }
  const response = await fetch(`${API_URL}/api/v1/sources/transcript`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, transcript }),
  });
  return handleResponse<SourceResponse>(response);
}

export async function generateStudyOutputs(
  sourceId: string,
  language: string = "English"
): Promise<GenerateResponse> {
  if (!API_URL) {
    throw new Error("API URL is missing. Check frontend/.env.local");
  }

  const response = await fetch(
    `${API_URL}/api/v1/sources/${sourceId}/generate?language=${encodeURIComponent(language)}`,
    {
      method: "POST",
    }
  );

  return handleResponse<GenerateResponse>(response);
}
