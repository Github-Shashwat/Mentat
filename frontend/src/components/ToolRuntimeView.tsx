import { History, Play } from "lucide-react";

import type { ToolRuntimeViewProps } from "../types";

export function ToolRuntimeView(props: ToolRuntimeViewProps) {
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
