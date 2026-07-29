import { CircleStop, Send } from "lucide-react";

import type { ChatComposerProps } from "../types";

export function ChatComposer(props: ChatComposerProps) {
  return (
    <footer className="composer">
      <textarea
        value={props.input}
        placeholder="Ask Mentat..."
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
  );
}
