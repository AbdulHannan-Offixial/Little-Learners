import { useEffect, useRef, useState } from "react";

/** Prefer an English voice when the browser exposes one; never throw. */
function pickEnglishVoice(): SpeechSynthesisVoice | undefined {
  try {
    return speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith("en"));
  } catch {
    return undefined;
  }
}

function speak(text: string, onEnd: () => void): SpeechSynthesisUtterance | null {
  if (!("speechSynthesis" in window)) return null;
  try {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    u.rate = 0.9;
    u.onend = () => onEnd();
    u.onerror = () => onEnd();

    const start = () => {
      const voice = pickEnglishVoice();
      if (voice) u.voice = voice;
      speechSynthesis.speak(u);
    };

    if (speechSynthesis.getVoices().length === 0) {
      const once = () => {
        speechSynthesis.removeEventListener("voiceschanged", once);
        start();
      };
      speechSynthesis.addEventListener("voiceschanged", once);
      // If voices appear synchronously after registering, start now and drop the listener.
      queueMicrotask(() => {
        if (speechSynthesis.getVoices().length > 0) {
          speechSynthesis.removeEventListener("voiceschanged", once);
          start();
        }
      });
    } else {
      start();
    }
    return u;
  } catch {
    onEnd();
    return null;
  }
}

/** Browser TTS / optional audio URL; button toggles Listen ↔ Stop. */
export function Listen({ text, audio }: { text: string; audio?: string }) {
  const [speaking, setSpeaking] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if ("speechSynthesis" in window) {
        try { speechSynthesis.cancel(); } catch { /* ignore */ }
      }
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const stop = () => {
    if ("speechSynthesis" in window) {
      try { speechSynthesis.cancel(); } catch { /* ignore */ }
    }
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    setSpeaking(false);
  };

  const start = () => {
    if (audio) {
      const a = new Audio(audio);
      audioRef.current = a;
      a.onended = () => { audioRef.current = null; setSpeaking(false); };
      a.onerror = () => { audioRef.current = null; setSpeaking(false); };
      setSpeaking(true);
      a.play().catch(() => setSpeaking(false));
      return;
    }
    setSpeaking(true);
    speak(text, () => setSpeaking(false));
  };

  return (
    <button
      type="button"
      className="shell-listen"
      aria-label={speaking ? "Stop listening" : "Listen to this"}
      onClick={() => (speaking ? stop() : start())}
    >
      {speaking ? "⏹ Stop" : "🔊 Listen"}
    </button>
  );
}
