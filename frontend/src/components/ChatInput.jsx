import React, { useRef, useState } from "react";
import { Send } from "lucide-react";
import VoiceButton from "./VoiceButton.jsx";

export default function ChatInput({ onSend, disabled }) {
  const [value, setValue] = useState("");
  const textareaRef = useRef(null);

  function submit() {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setValue("");
    textareaRef.current?.focus();
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <div className="composer">
      <div className="composer-inner">
        <textarea
          ref={textareaRef}
          rows={1}
          placeholder="Ask about registration, exams, hostels, fees..."
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
        />
        <VoiceButton disabled={disabled} onResult={(text) => setValue((prev) => (prev ? prev + " " + text : text))} />
        <button className="send-btn" onClick={submit} disabled={disabled || !value.trim()} aria-label="Send question">
          <Send size={16} />
        </button>
      </div>
      <div className="composer-hint">Press Enter to send, Shift+Enter for a new line.</div>
    </div>
  );
}
