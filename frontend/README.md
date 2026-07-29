# Frontend

## Responsibility

The frontend is the React + TypeScript workspace for chat, tools, tasks, and memory.

## Important Files

- `src/App.tsx`: application state and API orchestration
- `src/components/`: reusable workspace views
- `src/lib/api.ts`: typed API client
- `src/types.ts`: UI prop and view types
- `src/styles.css`: global workspace styling

## Request Flow

`App.tsx` loads backend state, passes data into view components, and calls `lib/api.ts` functions in response to user actions.

## Extension Points

Add new components under `src/components` and keep backend API calls centralized in `src/lib/api.ts`.
