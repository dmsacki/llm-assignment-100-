import React, { useState } from "react";
import { Search } from "lucide-react";

export default function SearchBar({ messages, onJumpTo }) {
  const [query, setQuery] = useState("");

  function handleChange(e) {
    const q = e.target.value;
    setQuery(q);
    if (!q.trim()) {
      onJumpTo(null);
      return;
    }
    const lower = q.toLowerCase();
    const match = messages.find((m) => m.text && m.text.toLowerCase().includes(lower));
    onJumpTo(match ? match.id : null);
  }

  return (
    <div className="search-wrap">
      <Search size={14} />
      <input
        type="text"
        placeholder="Search this conversation"
        value={query}
        onChange={handleChange}
        aria-label="Search conversation"
      />
    </div>
  );
}
