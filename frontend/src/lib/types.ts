export interface AppSettings {
  llm_base_url: string;
  llm_api_key: string | null;
  llm_model_name: string;
  llm_temperature: number;
  llm_max_tokens: number;
  disable_thinking: boolean;
  preferred_languages: string[];
  chunk_size: number;
  chunk_overlap: number;
  obsidian_vault_subpath: string;
  obsidian_auto_export: boolean;
}

export interface Prompt {
  key: string;
  label: string;
  content: string;
  is_default: boolean;
  updated_at: string | null;
}

export interface Job {
  id: string;
  type: string;
  status: "queued" | "running" | "succeeded" | "failed";
  progress: number;
  message: string | null;
  error_message: string | null;
}

export interface Source {
  id: string;
  title: string;
  type: "youtube" | "upload" | "recording";
  url: string | null;
  channel: string | null;
  duration_seconds: number | null;
  created_at: string | null;
}

export interface Summary {
  id: string;
  source: Source;
  model_name: string;
  created_at: string | null;
}

export interface SummaryDetail extends Summary {
  summary_markdown: string;
  transcript_text: string;
}
