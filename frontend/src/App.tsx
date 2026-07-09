import {
  Activity,
  Bot,
  Brain,
  CircleStop,
  ClipboardList,
  Database,
  History,
  MessageSquarePlus,
  Play,
  Search,
  Send,
  ShieldAlert,
  Wrench,
  Wifi
} from "lucide-react";
import { useEffect, useState } from "react";
import {
  WS_BASE_URL,
  createSession,
  createTask,
  cancelTask,
  executeTool,
  getIndexStatus,
  getHealth,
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

interface UiMessage {
  role: "user" | "assistant";
  content: string;
}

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
  const [view, setView] = useState<"chat" | "tools" | "tasks" | "memory">("chat");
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
      <aside className="sidebar">
        <div className="brand">
          <Bot size={24} />
          <div>
            <strong>Sentinel AI</strong>
            <span>
              {view === "chat"
                ? "AI Core"
                : view === "tools"
                  ? "Tool Runtime"
                  : view === "tasks"
                    ? "Planner"
                    : "Memory"}
            </span>
          </div>
        </div>
        <button className="primary-action" type="button" onClick={handleCreateSession}>
          <MessageSquarePlus size={18} /> New conversation
        </button>
        <div className="session-list">
          {sessions.map((session) => (
            <button
              className={session.id === activeSessionId ? "session active" : "session"}
              key={session.id}
              type="button"
              onClick={() => setActiveSessionId(session.id)}
            >
              <span>{session.title}</span>
              <small>{new Date(session.updated_at).toLocaleDateString()}</small>
            </button>
          ))}
        </div>
      </aside>

      <section className="chat-panel">
        <header className="topbar">
          <div className="connection">
            <Wifi size={18} />
            <span className={health ? "online" : "pending"}>{health ? "Connected" : "Checking"}</span>
          </div>
          <div className="view-tabs">
            <button className={view === "chat" ? "active" : ""} type="button" onClick={() => setView("chat")}>
              <Bot size={16} /> Chat
            </button>
            <button className={view === "tools" ? "active" : ""} type="button" onClick={() => setView("tools")}>
              <Wrench size={16} /> Tools
            </button>
            <button className={view === "tasks" ? "active" : ""} type="button" onClick={() => setView("tasks")}>
              <ClipboardList size={16} /> Tasks
            </button>
            <button className={view === "memory" ? "active" : ""} type="button" onClick={() => setView("memory")}>
              <Brain size={16} /> Memory
            </button>
          </div>
          <div className="model-select">
            <span>Model</span>
            <select value={selectedModelId} onChange={(event) => void handleModelChange(event.target.value)}>
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.display_name}
                </option>
              ))}
            </select>
          </div>
        </header>

        <section className="model-strip">
          {view === "chat" ? <Activity size={18} /> : <ShieldAlert size={18} />}
          <strong>
            {view === "chat"
              ? (activeModel?.display_name ?? "No model selected")
              : view === "tools"
                ? "Secure Tool Runtime"
                : view === "tasks"
                  ? "Autonomous Planner"
                  : "Sentinel Memory"}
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
          <ChatView
            messages={messages}
            streaming={streaming}
            error={error}
            input={input}
            setInput={setInput}
            sendMessage={sendMessage}
            cancelStreaming={cancelStreaming}
          />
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

function ChatView(props: {
  messages: UiMessage[];
  streaming: boolean;
  error: string | null;
  input: string;
  setInput: (value: string) => void;
  sendMessage: () => void;
  cancelStreaming: () => void;
}) {
  return (
    <>
      <section className="messages" aria-live="polite">
        {props.messages.length === 0 ? (
          <div className="empty-state">
            <h1>Sentinel AI Core</h1>
            <p>Local model chat, sessions, prompt loading, and streaming are wired for the next planner phase.</p>
          </div>
        ) : (
          props.messages.map((message, index) => (
            <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
              <span>{message.role}</span>
              <p>{message.content || (props.streaming && message.role === "assistant" ? "Thinking..." : "")}</p>
            </article>
          ))
        )}
        {props.streaming ? <div className="typing-indicator">Streaming tokens...</div> : null}
        {props.error ? <div className="error-banner">{props.error}</div> : null}
      </section>
      <footer className="composer">
        <textarea
          value={props.input}
          placeholder="Ask Sentinel AI..."
          onChange={(event) => props.setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              props.sendMessage();
            }
          }}
        />
        {props.streaming ? (
          <button type="button" onClick={props.cancelStreaming} aria-label="Cancel generation">
            <CircleStop size={20} />
          </button>
        ) : (
          <button type="button" onClick={props.sendMessage} aria-label="Send message">
            <Send size={20} />
          </button>
        )}
      </footer>
    </>
  );
}

function ToolRuntimeView(props: {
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
}) {
  return (
    <>
      <section className="tool-workspace">
        <div className="tool-explorer">
          <h2>Tool Explorer</h2>
          {props.tools.map((tool) => (
            <button
              className={tool.name === props.selectedToolName ? "tool-item active" : "tool-item"}
              key={tool.name}
              type="button"
              onClick={() => {
                props.setSelectedToolName(tool.name);
                props.setToolInput(JSON.stringify(tool.examples[0] ?? {}, null, 2));
                props.setToolApproved(false);
              }}
            >
              <span>{tool.name}</span>
              <small>
                {tool.category} / {tool.health}
              </small>
            </button>
          ))}
        </div>
        <div className="tool-details">
          <h2>{props.selectedTool?.name ?? "No tool selected"}</h2>
          <p>{props.selectedTool?.description}</p>
          <div className="permission-list">
            {props.selectedTool?.permissions.map((permission) => (
              <span className={`risk ${permission.risk_level}`} key={permission.name}>
                {permission.name} / {permission.risk_level}
              </span>
            ))}
          </div>
          <textarea value={props.toolInput} onChange={(event) => props.setToolInput(event.target.value)} />
          <label className="approval">
            <input
              type="checkbox"
              checked={props.toolApproved}
              onChange={(event) => props.setToolApproved(event.target.checked)}
            />
            Approve this execution
          </label>
          <button className="primary-action" type="button" onClick={props.runTool} disabled={props.runningTool}>
            <Play size={16} /> {props.runningTool ? "Running" : "Execute tool"}
          </button>
          {props.error ? <div className="error-banner">{props.error}</div> : null}
        </div>
        <div className="tool-inspector">
          <h2>
            <History size={16} /> Execution History
          </h2>
          {props.history.slice(0, 8).map((record) => (
            <article className="history-record" key={record.id}>
              <strong>{record.tool}</strong>
              <span className={`status ${record.status}`}>{record.status}</span>
              <small>{Math.round(record.duration_ms)} ms</small>
              <pre>{JSON.stringify(record.output ?? record.errors, null, 2)}</pre>
            </article>
          ))}
        </div>
      </section>
      <footer className="live-console">Live Output Console / Execution Timeline</footer>
    </>
  );
}

function TaskDashboard(props: {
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
}) {
  const progress = props.activeTask?.plan?.steps.length
    ? Math.round(
        (props.activeTask.plan.steps.filter((step) => step.status === "completed").length /
          props.activeTask.plan.steps.length) *
          100
      )
    : 0;
  const currentStep =
    props.activeTask?.plan?.steps.find((step) => ["pending", "running", "failed"].includes(step.status)) ??
    props.activeTask?.plan?.steps[(props.activeTask?.plan?.steps.length ?? 0) - 1] ??
    null;
  const currentObservation =
    props.activeTask?.observations[(props.activeTask?.observations.length ?? 0) - 1] ?? null;

  return (
    <>
      <section className="task-dashboard">
        <div className="task-create-panel">
          <h2>Task Dashboard</h2>
          <textarea value={props.taskGoal} onChange={(event) => props.setTaskGoal(event.target.value)} />
          <label className="approval">
            <input
              type="checkbox"
              checked={props.taskApproved}
              onChange={(event) => props.setTaskApproved(event.target.checked)}
            />
            Approve high-risk tool actions for this task
          </label>
          <button className="primary-action" type="button" onClick={props.runTask} disabled={props.runningTask}>
            <Play size={16} /> {props.runningTask ? "Planning" : "Run task"}
          </button>
          {props.activeTask ? (
            <button className="secondary-action" type="button" onClick={() => props.cancelTask(props.activeTask!.id)}>
              Cancel active task
            </button>
          ) : null}
          {props.error ? <div className="error-banner">{props.error}</div> : null}
          <h3>Task History</h3>
          {props.tasks.slice(0, 8).map((task) => (
            <article className="task-history-item" key={task.id}>
              <strong>{task.goal}</strong>
              <span className={`status ${task.status}`}>{task.status}</span>
              <small>{new Date(task.created_at).toLocaleString()}</small>
            </article>
          ))}
        </div>

        <div className="task-status-panel">
          <h2>Planner Status</h2>
          <div className="progress-track">
            <span style={{ width: `${progress}%` }} />
          </div>
          <p>{progress}% complete</p>
          <div className="status-grid">
            <div>
              <dt>Workflow</dt>
              <dd>{props.activeTask?.plan?.workflow ?? "Not selected"}</dd>
            </div>
            <div>
              <dt>Current step</dt>
              <dd>{currentStep?.title ?? "Idle"}</dd>
            </div>
            <div>
              <dt>Current tool</dt>
              <dd>{currentStep?.tool ?? "None"}</dd>
            </div>
            <div>
              <dt>Observation</dt>
              <dd>{currentObservation?.summary ?? "No observation yet"}</dd>
            </div>
          </div>
          <h3>Execution Tree</h3>
          <div className="execution-tree">
            {props.activeTask?.plan?.steps.map((step) => (
              <article key={step.id}>
                <span className={`status ${step.status}`}>{step.status}</span>
                <strong>{step.title}</strong>
                <small>{step.tool ?? "planner"} / attempts {step.attempts}</small>
              </article>
            ))}
          </div>
        </div>

        <div className="task-graph-panel">
          <h2>Execution Graph</h2>
          <div className="graph-viewer">
            {props.activeTask?.graph.nodes.map((node) => (
              <div className={`graph-node ${node.status}`} key={node.id}>
                <strong>{node.label}</strong>
                <small>{node.kind}</small>
              </div>
            ))}
          </div>
          <h3>Edges</h3>
          <div className="edge-list">
            {props.activeTask?.graph.edges.map((edge, index) => (
              <span key={`${edge.source}-${edge.target}-${index}`}>
                {edge.source} {"->"} {edge.target} {edge.label ? `(${edge.label})` : ""}
              </span>
            ))}
          </div>
        </div>

        <div className="timeline-panel">
          <h2>Timeline Viewer</h2>
          {props.activeTask?.timeline.map((event) => (
            <article className="timeline-event" key={event.id}>
              <span>{event.phase}</span>
              <p>{event.summary}</p>
              <small>{new Date(event.timestamp).toLocaleTimeString()}</small>
            </article>
          ))}
        </div>
      </section>
      <footer className="live-console">Tool Logs / Planner Summaries / Completion Stream</footer>
    </>
  );
}

function MemoryExplorer(props: {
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
}) {
  const visibleResults = props.results.length > 0 ? props.results.map((result) => result.memory) : props.memories;
  const selected = visibleResults[0] ?? null;

  return (
    <>
      <section className="memory-workspace">
        <div className="memory-panel">
          <h2>Memory Explorer</h2>
          <div className="search-row">
            <input value={props.query} onChange={(event) => props.setQuery(event.target.value)} />
            <button type="button" onClick={props.runSearch}>
              <Search size={16} /> Search
            </button>
          </div>
          <div className="memory-list">
            {visibleResults.slice(0, 12).map((memory) => (
              <article className="memory-item" key={memory.id}>
                <strong>{memory.title}</strong>
                <span>{memory.type} / {memory.source}</span>
                <small>{new Date(memory.updated_at).toLocaleString()}</small>
              </article>
            ))}
          </div>
        </div>

        <div className="memory-panel">
          <h2>Document Index</h2>
          <div className="search-row">
            <input value={props.indexPath} onChange={(event) => props.setIndexPath(event.target.value)} />
            <button type="button" onClick={props.runIndexing} disabled={props.indexing}>
              {props.indexing ? "Indexing" : "Index"}
            </button>
          </div>
          <div className="status-grid">
            <div>
              <dt>Indexed</dt>
              <dd>{props.indexStatus?.indexed_files ?? 0}</dd>
            </div>
            <div>
              <dt>Skipped</dt>
              <dd>{props.indexStatus?.skipped_files ?? 0}</dd>
            </div>
            <div>
              <dt>Failed</dt>
              <dd>{props.indexStatus?.failed_files ?? 0}</dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>{props.indexStatus?.running ? "Running" : "Idle"}</dd>
            </div>
          </div>
          {props.error ? <div className="error-banner">{props.error}</div> : null}
        </div>

        <div className="memory-panel memory-inspector">
          <h2>Memory Inspector</h2>
          {selected ? (
            <>
              <strong>{selected.title}</strong>
              <p>{selected.content.slice(0, 1200)}</p>
              <pre>{JSON.stringify(selected.metadata, null, 2)}</pre>
            </>
          ) : (
            <p className="muted">No memories indexed yet.</p>
          )}
        </div>

        <div className="memory-panel">
          <h2>Knowledge Graph Viewer</h2>
          <div className="graph-viewer">
            {props.graph?.nodes.slice(0, 24).map((node) => (
              <div className="graph-node" key={node.id}>
                <strong>{node.label}</strong>
                <small>{node.kind}</small>
              </div>
            ))}
          </div>
          <h3>Relations</h3>
          <div className="edge-list">
            {props.graph?.edges.slice(0, 24).map((edge, index) => (
              <span key={`${edge.source}-${edge.target}-${index}`}>
                {edge.source} {"->"} {edge.target} ({edge.relationship})
              </span>
            ))}
          </div>
        </div>

        <div className="timeline-panel">
          <h2>Memory Timeline</h2>
          {props.memories.slice(0, 10).map((memory) => (
            <article className="timeline-event" key={memory.id}>
              <span>{memory.type}</span>
              <p>{memory.title}</p>
              <small>{new Date(memory.created_at).toLocaleString()}</small>
            </article>
          ))}
        </div>
      </section>
      <footer className="live-console">Background Indexing / Consolidation / Knowledge Cleanup</footer>
    </>
  );
}
