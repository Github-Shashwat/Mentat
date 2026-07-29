# Desktop

## Responsibility

The desktop folder contains the Tauri shell for packaging Mentat as a local desktop application.

## Important Files

- `package.json`: desktop package metadata
- `src-tauri/tauri.conf.json`: product name, identifier, window defaults, build hooks
- `src-tauri/src/main.rs`: Tauri application entry point

## Request Flow

The desktop shell launches the frontend build and points the window at the local Vite or bundled frontend assets. Backend behavior remains owned by the Python service.

## Extension Points

Add desktop-native capabilities through Tauri commands only when they belong in the shell rather than the backend tool runtime.
