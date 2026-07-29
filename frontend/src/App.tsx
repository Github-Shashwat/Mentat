import { Activity, Database, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";

import { ChatComposer } from "./components/ChatComposer";
import { ChatView } from "./components/ChatView";
import { MemoryExplorer } from "./components/MemoryExplorer";
import { Sidebar } from "./components/Sidebar";
import { TaskDashboard } from "./components/TaskDashboard";
import { ToolRuntimeView } from "./components/ToolRuntimeView";
import { TopBar } from "./components/TopBar";
import {
  WS_BASE_URL,
  cancelTask,
  createSession,
  createTask,
  executeTool,
  getHealth,
  getIndexStatus,
  getKnowledgeGraph,
  getMemory,
  getModels,
  getSessions,
  getTasks,
  getToolHistory,
  getTools,
  indexMemory,
  searchMemory,
  selectModel,
  type ConversationSession,
  type HealthResponse,
  type IndexStatus,
  type KnowledgeGraph,
  type MemoryRecord,
  type MemorySearchResult,
  type ModelInfo,
  type StreamChunk,
  type TaskRecord,
  type ToolExecutionRecord,
  type ToolMetadata
} from "./lib/api";
import type { UiMessage, ViewMode } from "./types";

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<string>("");
  const [sessions, setSessions] = useState<ConversationSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [socket, setSocket] = useState<WebSocket | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<ViewMode>("chat");
  const [tools, setTools] = useState<ToolMetadata[]>([]);
  const [selectedToolName, setSelectedToolName] = useState("");
  const [toolInput, setToolInput] = useState("{\n  \"action\": \"list\",\n  \"directory\": \".\"\n}");
  const [toolApproved, setToolApproved] = useState(false);
  const [toolHistory, setToolHistory] = useState<ToolExecutionRecord[]>([]);
  const [runningTool, setRunningTool] = useState(false);
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [taskGoal, setTaskGoal] = useState("Show git status");
  const [taskApproved, setTaskApproved] = useState(false);
  const [runningTask, setRunningTask] = useState(false);
  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [memoryResults, setMemoryResults] = useState<MemorySearchResult[]>([]);
  const [memoryQuery, setMemoryQuery] = useState("project workflow preferences");
  const [indexPath, setIndexPath] = useState("docs");
  const [indexStatus, setIndexStatus] = useState<IndexStatus | null>(null);
  const [knowledgeGraph, setKnowledgeGraph] = useState<KnowledgeGraph | null>(null);
  const [indexing, setIndexing] = useState(false);

  const activeSession = sessions.find((session) => session.id === activeSessionId) ?? null;
  const activeModel = models.find((model) => model.id === selectedModelId) ?? null;
  const selectedTool = tools.find((tool) => tool.name === selectedToolName) ?? null;
  const activeTask = tasks[0] ?? null;

  useEffect(() => {
    void refresh();
  }, []);

  async function refresh() {
    try {
      const [
        healthResponse,
        modelResponse,
        sessionResponse,
        toolResponse,
        historyResponse,
        taskResponse,
        memoryResponse,
        indexResponse,
        graphResponse
      ] = await Promise.all([
        getHealth(),
        getModels(),
        getSessions(),
        getTools(),
        getToolHistory(),
        getTasks(),
        getMemory(),
        getIndexStatus(),
        getKnowledgeGraph()
      ]);
      setHealth(healthResponse);
      setModels(modelResponse);
      setSelectedModelId((current) => current || modelResponse[0]?.id || "");
      setSessions(sessionResponse.sessions);
      setActiveSessionId(sessionResponse.active_session_id ?? sessionResponse.sessions[0]?.id ?? null);
      setTools(toolResponse);
      setSelectedToolName((current) => current || toolResponse[0]?.name || "");
      setToolHistory(historyResponse);
      setTasks(taskResponse);
      setMemories(memoryResponse);
      setIndexStatus(indexResponse);
      setKnowledgeGraph(graphResponse);
      setError(null);
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Backend unavailable");
    }
  }

  useEffect(() => {
    if (!activeSession) {
      setMessages([]);
      return;
    }
    setMessages(
      activeSession.messages
        .filter((message) => message.role === "user" || message.role === "assistant")
        .map((message) => ({ role: message.role as "user" | "assistant", content: message.content }))
    );
  }, [activeSession]);

  async function handleCreateSession() {
    const session = await createSession();
    setSessions((current) => [session, ...current]);
    setActiveSessionId(session.id);
    setMessages([]);
  }

  async function handleModelChange(modelId: string) {
    const model = await selectModel(modelId);
    setSelectedModelId(model.id);
  }

  function sendMessage() {
    const trimmed = input.trim();
    if (!trimmed || streaming) {
      return;
    }
    const ws = new WebSocket(`${WS_BASE_URL}/api/chat/stream`);
    setSocket(ws);
    setStreaming(true);
    setMessages((current) => [...current, { role: "user", content: trimmed }, { role: "assistant", content: "" }]);
    setInput("");
    ws.onopen = () => {
      ws.send(JSON.stringify({ message: trimmed, session_id: activeSessionId, model_id: selectedModelId || null }));
    };
    ws.onmessage = (event) => {
      const chunk = JSON.parse(event.data) as StreamChunk;
      if (chunk.type === "session" && chunk.session_id) {
        setActiveSessionId(chunk.session_id);
      }
      if (chunk.type === "token") {
        setMessages((current) => {
          const next = [...current];
          const last = next[next.length - 1];
          if (last?.role === "assistant") {
            next[next.length - 1] = { ...last, content: last.content + chunk.content };
          }
          return next;
        });
      }
      if (chunk.type === "error") {
        setError(chunk.content);
      }
      if (chunk.type === "finished" || chunk.type === "cancelled" || chunk.type === "error") {
        setStreaming(false);
        ws.close();
        void getSessions().then((sessionResponse) => setSessions(sessionResponse.sessions));
      }
    };
    ws.onerror = () => {
      setError("Streaming connection failed");
      setStreaming(false);
    };
    ws.onclose = () => {
      setStreaming(false);
      setSocket(null);
    };
  }

  function cancelStreaming() {
    socket?.send(JSON.stringify({ type: "cancel" }));
    socket?.close();
    setStreaming(false);
  }

  async function runTool() {
    if (!selectedTool) {
      return;
    }
    setRunningTool(true);
    try {
      const parsed = JSON.parse(toolInput) as Record<string, unknown>;
      const record = await executeTool({
        tool: selectedTool.name,
        input: parsed,
        approved: toolApproved,
        timeout_seconds: 30
      });
      setToolHistory((current) => [record, ...current]);
      setError(record.status === "denied" ? record.errors.join(" ") : null);
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Tool execution failed");
    } finally {
      setRunningTool(false);
    }
  }

  async function runTask() {
    const goal = taskGoal.trim();
    if (!goal) {
      return;
    }
    setRunningTask(true);
    try {
      const task = await createTask({ goal, approved: taskApproved });
      setTasks((current) => [task, ...current.filter((existing) => existing.id !== task.id)]);
      setError(null);
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Task execution failed");
    } finally {
      setRunningTask(false);
    }
  }

  async function cancelActiveTask(taskId: string) {
    const task = await cancelTask(taskId);
    setTasks((current) => [task, ...current.filter((existing) => existing.id !== task.id)]);
  }

  async function runMemorySearch() {
    const results = await searchMemory(memoryQuery);
    setMemoryResults(results);
  }

  async function runIndexing() {
    setIndexing(true);
    try {
      const status = await indexMemory(indexPath, true);
      const [memoryResponse, graphResponse] = await Promise.all([getMemory(), getKnowledgeGraph()]);
      setIndexStatus(status);
      setMemories(memoryResponse);
      setKnowledgeGraph(graphResponse);
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Indexing failed");
    } finally {
      setIndexing(false);
    }
  }

  return (
    <main className="workspace-shell">
      <Sidebar
        view={view}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onCreateSession={handleCreateSession}
        onSelectSession={setActiveSessionId}
      />

      <section className="chat-panel">
        <TopBar
          healthAvailable={health !== null}
          view={view}
          setView={setView}
          models={models}
          selectedModelId={selectedModelId}
          onModelChange={(modelId) => void handleModelChange(modelId)}
        />

        <section className="model-strip">
          {view === "chat" ? <Activity size={18} /> : <ShieldAlert size={18} />}
          <strong>
            {view === "chat"
              ? (activeModel?.display_name ?? "No model selected")
              : view === "tools"
                ? "Secure Tool Runtime"
                : view === "tasks"
                  ? "Autonomous Planner"
                  : "Mentat Memory"}
          </strong>
          <span>
            {view === "chat"
              ? activeModel
                ? `${activeModel.provider} / ${activeModel.context_length} ctx`
                : "Waiting"
              : view === "tools"
                ? "Every action is mediated by permissions and structured execution."
                : view === "tasks"
                  ? "Plans, executes, observes, critiques, and records task progress."
                  : "Persistent cognitive memory, semantic search, and indexed knowledge."}
          </span>
          {view === "chat" ? <Database size={18} /> : null}
          {view === "chat" ? <span>{activeSession?.title ?? "No active session"}</span> : null}
        </section>

        {view === "chat" ? (
          <>
            <ChatView messages={messages} streaming={streaming} error={error} />
            <ChatComposer
              input={input}
              setInput={setInput}
              streaming={streaming}
              sendMessage={sendMessage}
              cancelStreaming={cancelStreaming}
            />
          </>
        ) : view === "tools" ? (
          <ToolRuntimeView
            tools={tools}
            selectedToolName={selectedToolName}
            setSelectedToolName={setSelectedToolName}
            selectedTool={selectedTool}
            toolInput={toolInput}
            setToolInput={setToolInput}
            toolApproved={toolApproved}
            setToolApproved={setToolApproved}
            runningTool={runningTool}
            runTool={runTool}
            history={toolHistory}
            error={error}
          />
        ) : view === "tasks" ? (
          <TaskDashboard
            tasks={tasks}
            activeTask={activeTask}
            taskGoal={taskGoal}
            setTaskGoal={setTaskGoal}
            taskApproved={taskApproved}
            setTaskApproved={setTaskApproved}
            runningTask={runningTask}
            runTask={runTask}
            cancelTask={cancelActiveTask}
            error={error}
          />
        ) : (
          <MemoryExplorer
            memories={memories}
            results={memoryResults}
            query={memoryQuery}
            setQuery={setMemoryQuery}
            runSearch={runMemorySearch}
            indexPath={indexPath}
            setIndexPath={setIndexPath}
            runIndexing={runIndexing}
            indexing={indexing}
            indexStatus={indexStatus}
            graph={knowledgeGraph}
            error={error}
          />
        )}
      </section>
    </main>
  );
}
