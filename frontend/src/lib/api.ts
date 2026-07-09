const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";
export const WS_BASE_URL = API_BASE_URL.replace(/^http/, "ws");

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  timestamp: string;
}

export interface ModelInfo {
  id: string;
  display_name: string;
  provider: string;
  model: string;
  family: string;
  context_length: number;
  temperature: number;
  timeout_seconds: number;
  enabled: boolean;
  description: string;
}

export interface ChatMessage {
  role: "system" | "developer" | "user" | "assistant" | "tool";
  content: string;
  created_at: string;
}

export interface ConversationSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  active_model_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface SessionListResponse {
  sessions: ConversationSession[];
  active_session_id: string | null;
}

export interface StreamChunk {
  type: "token" | "started" | "finished" | "cancelled" | "error" | "session" | "model";
  content: string;
  session_id: string | null;
  model_id: string | null;
  latency_ms: number | null;
}

export interface PermissionRequirement {
  name: string;
  description: string;
  risk_level: "low" | "medium" | "high";
  confirmation_required: boolean;
  dangerous: boolean;
}

export interface ToolMetadata {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  permissions: PermissionRequirement[];
  examples: Record<string, unknown>[];
  category: string;
  version: string;
  enabled: boolean;
  health: "healthy" | "degraded" | "unavailable";
}

export interface ToolExecutionRecord {
  id: string;
  tool: string;
  status: "success" | "error" | "denied" | "cancelled" | "timeout";
  started_at: string;
  finished_at: string;
  duration_ms: number;
  input: Record<string, unknown>;
  output: unknown;
  errors: string[];
  metadata: Record<string, unknown>;
}

export interface PlanStep {
  id: string;
  title: string;
  tool: string | null;
  tool_input: Record<string, unknown>;
  dependencies: string[];
  expected_output: string;
  status: "pending" | "running" | "completed" | "failed" | "skipped";
  attempts: number;
  max_attempts: number;
}

export interface TaskPlan {
  id: string;
  goal: string;
  workflow: string;
  steps: PlanStep[];
  status: "draft" | "running" | "completed" | "failed" | "cancelled" | "partial";
  expected_outputs: string[];
}

export interface TaskObservation {
  id: string;
  step_id: string;
  summary: string;
  errors: string[];
  warnings: string[];
  missing_information: string[];
  unexpected_outputs: string[];
  raw_output: unknown;
  created_at: string;
}

export interface ExecutionGraph {
  nodes: { id: string; label: string; kind: string; status: string }[];
  edges: { source: string; target: string; label: string }[];
}

export interface TimelineEvent {
  id: string;
  phase: string;
  summary: string;
  timestamp: string;
  metadata: Record<string, unknown>;
}

export interface TaskRecord {
  id: string;
  goal: string;
  status: "created" | "planning" | "running" | "completed" | "failed" | "cancelled" | "partial";
  approved: boolean;
  working_directory: string | null;
  plan: TaskPlan | null;
  observations: TaskObservation[];
  graph: ExecutionGraph;
  timeline: TimelineEvent[];
  final_response: string;
  created_at: string;
  updated_at: string;
}

export interface MemoryRecord {
  id: string;
  type: "working" | "episodic" | "semantic" | "knowledge";
  source: "task" | "conversation" | "document" | "tool" | "user" | "system";
  title: string;
  content: string;
  metadata: Record<string, unknown>;
  access_count: number;
  created_at: string;
  updated_at: string;
}

export interface MemorySearchResult {
  memory: MemoryRecord;
  score: {
    importance: number;
    recency: number;
    frequency: number;
    similarity: number;
  };
}

export interface KnowledgeGraph {
  nodes: { id: string; label: string; kind: string; metadata: Record<string, unknown> }[];
  edges: { source: string; target: string; relationship: string; metadata: Record<string, unknown> }[];
}

export interface IndexStatus {
  indexed_files: number;
  skipped_files: number;
  failed_files: number;
  running: boolean;
  last_indexed_at: string | null;
  errors: string[];
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  if (!response.ok) {
    throw new Error(`Health check failed with ${response.status}`);
  }
  return response.json() as Promise<HealthResponse>;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init
  });
  if (!response.ok) {
    throw new Error(`${path} failed with ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function getModels(): Promise<ModelInfo[]> {
  return request<ModelInfo[]>("/api/models");
}

export function selectModel(modelId: string): Promise<ModelInfo> {
  return request<ModelInfo>("/api/models/select", {
    method: "POST",
    body: JSON.stringify({ model_id: modelId })
  });
}

export function getSessions(): Promise<SessionListResponse> {
  return request<SessionListResponse>("/api/sessions");
}

export function createSession(title?: string): Promise<ConversationSession> {
  return request<ConversationSession>("/api/sessions", {
    method: "POST",
    body: JSON.stringify({ title })
  });
}

export async function deleteSession(sessionId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`Delete session failed with ${response.status}`);
  }
}

export async function getTools(): Promise<ToolMetadata[]> {
  const response = await request<{ tools: ToolMetadata[] }>("/api/tools");
  return response.tools;
}

export async function getToolHistory(): Promise<ToolExecutionRecord[]> {
  const response = await request<{ history: ToolExecutionRecord[] }>("/api/tools/history");
  return response.history;
}

export function executeTool(payload: {
  tool: string;
  input: Record<string, unknown>;
  approved: boolean;
  timeout_seconds?: number;
  working_directory?: string;
}): Promise<ToolExecutionRecord> {
  return request<ToolExecutionRecord>("/api/tools/execute", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function createTask(payload: {
  goal: string;
  approved: boolean;
  working_directory?: string;
}): Promise<TaskRecord> {
  return request<TaskRecord>("/api/tasks", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function getTasks(): Promise<TaskRecord[]> {
  return request<TaskRecord[]>("/api/tasks");
}

export function getTaskGraph(taskId: string): Promise<ExecutionGraph> {
  return request<ExecutionGraph>(`/api/tasks/${taskId}/graph`);
}

export function getTaskTimeline(taskId: string): Promise<TimelineEvent[]> {
  return request<TimelineEvent[]>(`/api/tasks/${taskId}/timeline`);
}

export function cancelTask(taskId: string): Promise<TaskRecord> {
  return request<TaskRecord>(`/api/tasks/${taskId}/cancel`, { method: "POST" });
}

export function getMemory(): Promise<MemoryRecord[]> {
  return request<MemoryRecord[]>("/api/memory");
}

export function searchMemory(query: string): Promise<MemorySearchResult[]> {
  return request<MemorySearchResult[]>("/api/memory/search", {
    method: "POST",
    body: JSON.stringify({ query, limit: 8 })
  });
}

export function indexMemory(path: string, recursive = true): Promise<IndexStatus> {
  return request<IndexStatus>("/api/memory/index", {
    method: "POST",
    body: JSON.stringify({ path, recursive })
  });
}

export function getKnowledgeGraph(): Promise<KnowledgeGraph> {
  return request<KnowledgeGraph>("/api/knowledge/graph");
}

export function getIndexStatus(): Promise<IndexStatus> {
  return request<IndexStatus>("/api/index/status");
}
