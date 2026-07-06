import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff } from "lucide-react";

/**
 * Uses the browser's built-in SpeechRecognition API (Chrome, Edge, Safari 14.1+).
 * No server-side speech processing is involved, so this works offline from the
 * backend's perspective -- it just fills the text input for the student to
 * review and send like any typed question.
 */
export default function VoiceButton({ onResult, disabled }) {
  const [supported, setSupported] = useState(true);
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef(null);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setSupported(false);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      onResult(transcript);
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);

    recognitionRef.current = recognition;
    return () => recognition.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!supported) return null;

  function toggle() {
    if (disabled) return;
    if (listening) {
      recognitionRef.current.stop();
      setListening(false);
    } else {
      setListening(true);
      recognitionRef.current.start();
    }
  }

  return (
    <button
      type="button"
      className={`icon-btn ${listening ? "recording" : ""}`}
      onClick={toggle}
      disabled={disabled}
      title={listening ? "Stop recording" : "Ask by voice"}
      aria-label={listening ? "Stop voice input" : "Start voice input"}
    >
      {listening ? <MicOff size={17} /> : <Mic size={17} />}
    </button>
  );
}
