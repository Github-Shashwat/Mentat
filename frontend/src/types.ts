import type {
  ConversationSession,
  IndexStatus,
  KnowledgeGraph,
  MemoryRecord,
  MemorySearchResult,
  ModelInfo,
  TaskRecord,
  ToolExecutionRecord,
  ToolMetadata
} from "./lib/api";

export type ViewMode = "chat" | "tools" | "tasks" | "memory";

export interface UiMessage {
  role: "user" | "assistant";
  content: string;
}

export interface SidebarProps {
  view: ViewMode;
  sessions: ConversationSession[];
  activeSessionId: string | null;
  onCreateSession: () => void;
  onSelectSession: (sessionId: string) => void;
}

export interface TopBarProps {
  healthAvailable: boolean;
  view: ViewMode;
  setView: (view: ViewMode) => void;
  models: ModelInfo[];
  selectedModelId: string;
  onModelChange: (modelId: string) => void;
}

export interface ChatViewProps {
  messages: UiMessage[];
  streaming: boolean;
  error: string | null;
}

export interface ChatComposerProps {
  input: string;
  setInput: (value: string) => void;
  streaming: boolean;
  sendMessage: () => void;
  cancelStreaming: () => void;
}

export interface ToolRuntimeViewProps {
  tools: ToolMetadata[];
  selectedToolName: string;
  setSelectedToolName: (name: string) => void;
  selectedTool: ToolMetadata | null;
  toolInput: string;
  setToolInput: (value: string) => void;
  toolApproved: boolean;
  setToolApproved: (value: boolean) => void;
  runningTool: boolean;
  runTool: () => void;
  history: ToolExecutionRecord[];
  error: string | null;
}

export interface TaskDashboardProps {
  tasks: TaskRecord[];
  activeTask: TaskRecord | null;
  taskGoal: string;
  setTaskGoal: (value: string) => void;
  taskApproved: boolean;
  setTaskApproved: (value: boolean) => void;
  runningTask: boolean;
  runTask: () => void;
  cancelTask: (taskId: string) => void;
  error: string | null;
}

export interface MemoryExplorerProps {
  memories: MemoryRecord[];
  results: MemorySearchResult[];
  query: string;
  setQuery: (value: string) => void;
  runSearch: () => void;
  indexPath: string;
  setIndexPath: (value: string) => void;
  runIndexing: () => void;
  indexing: boolean;
  indexStatus: IndexStatus | null;
  graph: KnowledgeGraph | null;
  error: string | null;
}
