export type UiLanguage = "en" | "ar";
export type ThemeMode = "light" | "dark";

export interface Citation {
  section_number?: string | number;
  section_title?: string;
  pages?: number[];
}

export interface ChatApiResponse {
  answer: string;
  language?: string;
  is_rtl?: boolean;
  is_refusal?: boolean;
  citations?: Citation[];
  provider?: string;
  model?: string;
  latency_ms?: number;
}

export interface HealthApiResponse {
  status: string;
  chunks_indexed?: number;
  embedding_provider?: string;
  embedding_model?: string;
  llm_providers_configured?: string[];
  telegram_configured?: boolean;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  isRtl: boolean;
  citations?: Citation[];
  provider?: string;
  latencyMs?: number;
  isLoading?: boolean;
  isError?: boolean;
}

export type TopicId = "academy" | "roadmaps" | "clubs" | "team";

export interface KnowledgeTopic {
  id: TopicId;
  labelEn: string;
  labelAr: string;
  accent: "teal" | "cyan" | "amber" | "violet";
  promptEn: string;
  promptAr: string;
}

export interface PromptCardItem {
  id: string;
  tag: string;
  tagAccent: "amber" | "cyan" | "teal";
  dir: "rtl" | "ltr";
  question: string;
  topicId: TopicId;
}

export interface MobileChipItem {
  id: string;
  tag: string;
  shortLabel: string;
  question: string;
  dir: "rtl" | "ltr";
}
