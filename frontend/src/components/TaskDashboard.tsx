import { Play } from "lucide-react";

import type { TaskDashboardProps } from "../types";

export function TaskDashboard(props: TaskDashboardProps) {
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
