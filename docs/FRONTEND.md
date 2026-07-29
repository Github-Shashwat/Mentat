# Frontend

## Purpose

The frontend is a React + TypeScript workspace for chat, tools, tasks, and memory exploration.

## Architecture

`frontend/src/App.tsx` owns application state and API orchestration. Reusable views live in `frontend/src/components`, shared API types live in `frontend/src/lib/api.ts`, and UI prop types live in `frontend/src/types.ts`.

## Request Flow

1. `App.tsx` loads health, models, sessions, tools, tasks, memory, and graph data on startup.
2. View components receive data and callbacks as props.
3. API functions in `lib/api.ts` call FastAPI endpoints.
4. Chat streaming uses a browser WebSocket and appends tokens to the active assistant message.

## Important Components

- `Sidebar`: brand, new conversation button, session list
- `TopBar`: connection status, view tabs, model selector
- `ChatView`: message transcript and empty state
- `ChatComposer`: message input, send, cancel
- `ToolRuntimeView`: tool explorer, execution form, history
- `TaskDashboard`: planner status, graph, timeline
- `MemoryExplorer`: memory search, indexing, graph viewer

## Extension Points

- Add new API calls to `frontend/src/lib/api.ts`.
- Keep view state in `App.tsx` until a workflow needs localized state.
- Add small view components under `frontend/src/components`.

## Future Improvements

- Add component tests for view rendering.
- Add WebSocket reconnection handling.
- Add task event streaming once backend task streams are expanded.
