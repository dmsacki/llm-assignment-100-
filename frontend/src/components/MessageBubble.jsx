import React, { useState } from "react";
import { ThumbsUp, Minus, ThumbsDown, BookOpen } from "lucide-react";
import { sendFeedback } from "../api";

export default function MessageBubble({ message, sessionId }) {
  const isUser = message.role === "user";
  const [rating, setRating] = useState(message.rating || null);
  const [sending, setSending] = useState(false);

  async function rate(value) {
    if (sending || isUser) return;
    setSending(true);
    try {
      await sendFeedback(sessionId, message.question || "", message.text, value);
      setRating(value);
    } catch (_) {
      // Feedback is best-effort; a failed rating shouldn't disrupt the chat.
    } finally {
      setSending(false);
    }
  }

  if (message.isError) {
    return (
      <div className="msg-row assistant" data-testid="error-message">
        <div className="avatar assistant">AI</div>
        <div className="error-bubble">{message.text}</div>
      </div>
    );
  }

  return (
    <div className={`msg-row ${isUser ? "user" : "assistant"}`}>
      <div className={`avatar ${isUser ? "user" : "assistant"}`}>{isUser ? "You" : "AI"}</div>
      <div>
        <div className="bubble">
          {message.pending ? (
            <span className="typing-dots">
              <span />
              <span />
              <span />
            </span>
          ) : (
            message.text
          )}

          {!isUser && !message.pending && message.sources && message.sources.length > 0 && (
            <div className="sources-block">
              <div className="sources-label">
                <BookOpen size={12} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                Sources
              </div>
              {message.sources.map((s, i) => (
                <div className="source-item" key={i}>
                  <span className="source-title">{s.title}</span> — {s.snippet}
                </div>
              ))}
            </div>
          )}
        </div>

        {!isUser && !message.pending && (
          <div className="msg-meta">
            {message.provider && <span className="provider-tag">{message.provider}</span>}
            {typeof message.latencyMs === "number" && <span>{message.latencyMs}ms</span>}
          </div>
        )}

        {!isUser && !message.pending && !message.isError && (
          <div className="feedback-row">
            <button
              className={`feedback-btn ${rating === "good" ? "selected good" : ""}`}
              onClick={() => rate("good")}
              aria-label="Rate answer as good"
            >
              <ThumbsUp size={12} /> Good
            </button>
            <button
              className={`feedback-btn ${rating === "average" ? "selected average" : ""}`}
              onClick={() => rate("average")}
              aria-label="Rate answer as average"
            >
              <Minus size={12} /> Average
            </button>
            <button
              className={`feedback-btn ${rating === "poor" ? "selected poor" : ""}`}
              onClick={() => rate("poor")}
              aria-label="Rate answer as poor"
            >
              <ThumbsDown size={12} /> Poor
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
