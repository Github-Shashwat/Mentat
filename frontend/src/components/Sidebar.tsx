import { Bot, MessageSquarePlus } from "lucide-react";

import { SessionList } from "./SessionList";
import type { SidebarProps, ViewMode } from "../types";

function viewLabel(view: ViewMode): string {
  if (view === "chat") {
    return "AI Core";
  }
  if (view === "tools") {
    return "Tool Runtime";
  }
  if (view === "tasks") {
    return "Planner";
  }
  return "Memory";
}

export function Sidebar(props: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <Bot size={24} />
        <div>
          <strong>Mentat</strong>
          <span>{viewLabel(props.view)}</span>
        </div>
      </div>
      <button className="primary-action" type="button" onClick={props.onCreateSession}>
        <MessageSquarePlus size={18} /> New conversation
      </button>
      <SessionList
        sessions={props.sessions}
        activeSessionId={props.activeSessionId}
        onSelectSession={props.onSelectSession}
      />
    </aside>
  );
}
