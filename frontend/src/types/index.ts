export type Knowledge = { id: number; category: string; title: string; content: string; source?: string; confidence: number; created_at: string; updated_at: string };
export type Memory = { id: number; category: string; content: string; source?: string; importance: number; confirmed: boolean; permanent: boolean; created_at: string; updated_at: string };
export type Document = { id: number; filename: string; content_type: string; size_bytes: number; status: string; extraction_method?: string; error?: string; created_at: string; updated_at: string };
export type Conversation = { id: number; title: string; summary?: string; created_at: string; updated_at: string };
