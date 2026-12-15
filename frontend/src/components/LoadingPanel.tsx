import { useEffect, useState } from "react";
import { Mascot } from "./shell/Mascot";

const MAIN = [
  "Making your lesson...",
  "Finding the best words for you...",
  "Sharpening my pencil...",
  "Mixing in some fun...",
  "Nearly ready to learn!",
] as const;

const FACTS = [
  "An octopus has three hearts.",
  "Honey almost never goes bad.",
  "K2 in Pakistan is the second-highest mountain in the world.",
  "The Pacific is the biggest ocean on Earth.",
  "Computers store everything as numbers, even pictures and songs.",
  "A bee flaps its wings hundreds of times every second.",
  "Mount Everest is the highest mountain above sea level.",
  "Your brain keeps growing stronger every time you learn something new.",
] as const;

/** Child-friendly long-wait screen with Cancel. */
export function LoadingPanel({ onCancel }: { onCancel: () => void }) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const id = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, []);

  const mainLine = MAIN[Math.floor(elapsed / 4) % MAIN.length];
  const fact = FACTS[Math.floor(Math.max(0, elapsed - 15) / 8) % FACTS.length];

  return (
    <div className="load-panel">
      <span className="load-sr" role="status" aria-live="polite">
        Making your lesson. Please wait.
      </span>
      <div className="load-mascot">
        <Mascot mood="idle" size="md" />
      </div>
      <p className="load-main" aria-hidden="true">
        {mainLine}
      </p>
      {elapsed >= 8 ? (
        <p className="load-note">Bigger lessons can take about a minute.</p>
      ) : null}
      {elapsed >= 15 ? (
        <div className="load-fact card">
          <p className="load-fact-label">Did you know?</p>
          <p className="load-fact-text" aria-hidden="true">
            {fact}
          </p>
        </div>
      ) : null}
      {elapsed >= 60 ? <p className="load-thanks">Thanks for waiting. Almost there!</p> : null}
      {elapsed >= 3 ? (
        <button type="button" className="btn alt load-cancel" onClick={onCancel}>
          Cancel
        </button>
      ) : null}
    </div>
  );
}
