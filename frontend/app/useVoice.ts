"use client";
import { useEffect, useRef, useState } from "react";

// Speech uses the browser's own engine: Chrome and Edge support it, Firefox does not.
export function useVoice(onText: (text: string) => void) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [problem, setProblem] = useState("");
  const recognition = useRef<any>(null);

  useEffect(() => {
    const w = window as any;
    setSupported(!!(w.SpeechRecognition || w.webkitSpeechRecognition));
    return () => recognition.current?.abort();
  }, []);

  function toggle() {
    if (listening) return recognition.current?.stop();
    const w = window as any;
    const r = new (w.SpeechRecognition || w.webkitSpeechRecognition)();
    r.lang = "en-IN"; // Indian English, which also writes Hinglish in Latin letters
    r.interimResults = true;
    r.onresult = (e: any) => onText(Array.from(e.results, (x: any) => x[0].transcript).join(" "));
    r.onerror = (e: any) =>
      setProblem(e.error === "not-allowed" ? "Allow the microphone to use voice." : "I did not catch that.");
    r.onend = () => setListening(false);
    recognition.current = r;
    setProblem("");
    setListening(true);
    r.start();
  }

  return { supported, listening, problem, toggle, stop: () => recognition.current?.abort() };
}

export function speak(text: string) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const words = new SpeechSynthesisUtterance(text.replaceAll("**", "").replaceAll("₹", "rupees "));
  words.lang = "en-IN";
  window.speechSynthesis.speak(words);
}
