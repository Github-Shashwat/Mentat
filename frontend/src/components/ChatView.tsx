import type { ChatViewProps } from "../types";

export function ChatView(props: ChatViewProps) {
  return (
    <section className="messages" aria-live="polite">
      {props.messages.length === 0 ? (
        <div className="empty-state">
          <h1>Mentat AI Core</h1>
          <p>Local model chat, sessions, prompt loading, and streaming are wired for autonomous workspace flows.</p>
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
  );
}
