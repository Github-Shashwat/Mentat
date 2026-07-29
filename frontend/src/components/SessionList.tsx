import type { ConversationSession } from "../lib/api";

export function SessionList(props: {
  sessions: ConversationSession[];
  activeSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
}) {
  return (
    <div className="session-list">
      {props.sessions.map((session) => (
        <button
          className={session.id === props.activeSessionId ? "session active" : "session"}
          key={session.id}
          type="button"
          onClick={() => props.onSelectSession(session.id)}
        >
          <span>{session.title}</span>
          <small>{new Date(session.updated_at).toLocaleDateString()}</small>
        </button>
      ))}
    </div>
  );
}
