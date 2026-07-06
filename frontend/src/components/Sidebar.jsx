import React from "react";
import { X } from "lucide-react";

const TOPICS = [
  "How do I register for courses?",
  "What are the examination rules?",
  "How do I use the library?",
  "How do I get ICT/Wi-Fi support?",
  "How do I apply for a hostel room?",
  "How do I pay my fees?",
  "When does the semester start?",
  "What is the student code of conduct?",
];

export default function Sidebar({ health, mobileOpen, onClose, onTopicClick }) {
  return (
    <aside className={`sidebar ${mobileOpen ? "mobile-open" : ""}`}>
      <div className="brand">
        <div className="seal">UD</div>
        <div>
          <div className="brand-title">UDSM AI</div>
          <div className="brand-subtitle">Student Support Assistant</div>
        </div>
        <button
          className="icon-btn"
          style={{ marginLeft: "auto", color: "#fff" }}
          onClick={onClose}
          aria-label="Close menu"
        >
          <X size={18} />
        </button>
      </div>

      <div>
        <div className="sidebar-section-label">Quick questions</div>
        <div className="topic-list">
          {TOPICS.map((t) => (
            <button key={t} className="topic-chip" onClick={() => onTopicClick(t)}>
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="sidebar-status">
        <div>
          <span className={`status-dot ${health?.status === "ok" ? "ok" : "down"}`} />
          {health?.status === "ok" ? "Backend connected" : "Backend unreachable"}
        </div>
        {health?.status === "ok" && (
          <>
            <div>Model: {health.llm_provider}</div>
            <div>Knowledge base: {health.knowledge_base_chunks} chunks</div>
            <div>Reranker: {health.reranker_enabled ? "on" : "off"}</div>
          </>
        )}
      </div>
    </aside>
  );
}
