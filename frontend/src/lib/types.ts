export type AskMode = "explain" | "implementation";

export type IngestionLog = {
  level: "info" | "error";
  message: string;
  timestamp: string;
};

export type CodeExample = {
  language: string;
  title?: string | null;
  code: string;
  source_url: string;
  page_title: string;
  section_title: string;
  usefulness_score?: number | null;
};

export type Citation = {
  url: string;
  page_title: string;
  section_title: string;
  snippet: string;
};

export type RetrievedChunk = {
  chunk_id: string;
  docset: string;
  chunk_type: "explanation" | "code";
  text: string;
  code_blocks: CodeExample[];
  source_url: string;
  canonical_url: string;
  page_title: string;
  section_title: string;
  heading_breadcrumb: string[];
  chunk_index: number;
  crawl_timestamp: string;
  retrieval_score: number;
};

export type AskResponse = {
  answer: string;
  implementation_steps: string[];
  code_examples: CodeExample[];
  citations: Citation[];
  retrieved_chunks: RetrievedChunk[];
  confidence: number;
};

export type StatusResponse = {
  indexed_documents: number;
  indexed_chunks: number;
  latest_sources: string[];
  embedding_model: string;
  llm_model: string;
};

export type IngestResponse = {
  docset: string;
  root_url: string;
  canonical_root_url: string;
  pages_crawled: number;
  chunks_indexed: number;
  logs: IngestionLog[];
};
