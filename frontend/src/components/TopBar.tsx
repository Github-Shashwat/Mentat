import { Bot, Brain, ClipboardList, Wifi, Wrench } from "lucide-react";

import type { TopBarProps } from "../types";

export function TopBar(props: TopBarProps) {
  return (
    <header className="topbar">
      <div className="connection">
        <Wifi size={18} />
        <span className={props.healthAvailable ? "online" : "pending"}>
          {props.healthAvailable ? "Connected" : "Checking"}
        </span>
      </div>
      <div className="view-tabs">
        <button className={props.view === "chat" ? "active" : ""} type="button" onClick={() => props.setView("chat")}>
          <Bot size={16} /> Chat
        </button>
        <button className={props.view === "tools" ? "active" : ""} type="button" onClick={() => props.setView("tools")}>
          <Wrench size={16} /> Tools
        </button>
        <button className={props.view === "tasks" ? "active" : ""} type="button" onClick={() => props.setView("tasks")}>
          <ClipboardList size={16} /> Tasks
        </button>
        <button className={props.view === "memory" ? "active" : ""} type="button" onClick={() => props.setView("memory")}>
          <Brain size={16} /> Memory
        </button>
      </div>
      <div className="model-select">
        <span>Model</span>
        <select value={props.selectedModelId} onChange={(event) => props.onModelChange(event.target.value)}>
          {props.models.map((model) => (
            <option key={model.id} value={model.id}>
              {model.display_name}
            </option>
          ))}
        </select>
      </div>
    </header>
  );
}
