import React, { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble.jsx";

export default function ChatWindow({ messages, sessionId, highlightId }) {
  const bottomRef = useRef(null);
  const highlightRef = useRef(null);

  useEffect(() => {
    if (highlightId && highlightRef.current) {
      highlightRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    } else {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, highlightId]);

  if (messages.length === 0) {
    return (
      <div className="chat-scroll">
        <div className="empty-state">
          <div className="seal">UD</div>
          <h2>Ask me anything about UDSM</h2>
          <p>
            Course registration, exams, the library, ICT support, hostels, fees, the academic
            calendar, or student conduct — pick a quick question on the left or type your own
            below.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-scroll">
      {messages.map((m) => (
        <div key={m.id} ref={m.id === highlightId ? highlightRef : null}>
          <MessageBubble message={m} sessionId={sessionId} />
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
