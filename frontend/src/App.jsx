import React, { useEffect, useRef, useState } from "react";
import { Menu } from "lucide-react";
import Sidebar from "./components/Sidebar.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import ChatInput from "./components/ChatInput.jsx";
import SearchBar from "./components/SearchBar.jsx";
import { askQuestion, getHealth, ApiError } from "./api";

function makeSessionId() {
  return "session-" + Math.random().toString(36).slice(2, 10);
}

let msgCounter = 0;
function nextId() {
  msgCounter += 1;
  return `m${msgCounter}`;
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const [health, setHealth] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [highlightId, setHighlightId] = useState(null);
  const sessionId = useRef(makeSessionId());

  useEffect(() => {
    let cancelled = false;
    async function poll() {
      try {
        const h = await getHealth();
        if (!cancelled) setHealth(h);
      } catch (_) {
        if (!cancelled) setHealth({ status: "down" });
      }
    }
    poll();
    const interval = setInterval(poll, 15000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  async function handleSend(question) {
    const userMsg = { id: nextId(), role: "user", text: question };
    const pendingId = nextId();
    const pendingMsg = { id: pendingId, role: "assistant", pending: true };

    setMessages((prev) => [...prev, userMsg, pendingMsg]);
    setSending(true);

    try {
      const result = await askQuestion(question, sessionId.current);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === pendingId
            ? {
                id: pendingId,
                role: "assistant",
                text: result.answer,
                sources: result.sources,
                provider: result.provider,
                latencyMs: result.latency_ms,
                question,
              }
            : m
        )
      );
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Something went wrong while contacting the assistant. Please try again.";
      setMessages((prev) =>
        prev.map((m) => (m.id === pendingId ? { id: pendingId, role: "assistant", text: message, isError: true } : m))
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="app-shell">
      <Sidebar
        health={health}
        mobileOpen={mobileOpen}
        onClose={() => setMobileOpen(false)}
        onTopicClick={(topic) => {
          setMobileOpen(false);
          handleSend(topic);
        }}
      />

      <div className="main-col">
        <div className="topbar">
          <button className="menu-btn" onClick={() => setMobileOpen(true)} aria-label="Open menu">
            <Menu size={20} />
          </button>
          <h1>Student Support Assistant</h1>
          <SearchBar messages={messages} onJumpTo={setHighlightId} />
        </div>

        <ChatWindow messages={messages} sessionId={sessionId.current} highlightId={highlightId} />

        <ChatInput onSend={handleSend} disabled={sending} />
      </div>
    </div>
  );
}
