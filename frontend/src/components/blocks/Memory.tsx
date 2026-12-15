import { useEffect, useRef, useState } from "react";
import type { MemoryBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

type Card = { id: number; pair: number; text: string };

const CHEERS = ["You found all the pairs!", "Great memory!", "Memory master!", "Well done!"];
const MATCH_NOTES = ["A pair!", "Nice match!", "You found a pair!"];

function fisherYates<T>(arr: T[]): T[] {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function buildCards(pairs: { a: string; b: string }[]): Card[] {
  const cards: Card[] = [];
  pairs.forEach((p, pair) => {
    cards.push({ id: cards.length, pair, text: p.a });
    cards.push({ id: cards.length, pair, text: p.b });
  });
  return fisherYates(cards);
}

function textsMatch(a: string, b: string): boolean {
  return a.trim().toLowerCase() === b.trim().toLowerCase();
}

function isMatch(x: Card, y: Card): boolean {
  return x.pair === y.pair || textsMatch(x.text, y.text);
}

/** Flip cards to find matching pairs; always finishes with onDone(true). */
export function Memory({ block, onDone }: { block: MemoryBlock; onDone: (ok?: boolean) => void }) {
  const pairs = block.pairs ?? [];
  const ready = pairs.length >= 2;
  const prompt = block.prompt ?? "Find the pairs";

  const { status, attempts, correct } = useBlockState(onDone);
  const [cards] = useState(() => (ready ? buildCards(pairs) : []));
  const [faceUp, setFaceUp] = useState<number[]>([]);
  const [matched, setMatched] = useState<number[]>([]);
  const [tries, setTries] = useState(0);
  const [note, setNote] = useState<string | null>(null);
  const [announce, setAnnounce] = useState("");
  const [flipId, setFlipId] = useState<number | null>(null);
  const hideTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearHide = () => {
    if (hideTimer.current !== null) {
      clearTimeout(hideTimer.current);
      hideTimer.current = null;
    }
  };

  useEffect(() => () => clearHide(), []);

  if (!ready) {
    return (
      <div className="card memory-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const nPairs = pairs.length;
  const pairsFound = matched.length / 2;

  const tap = (id: number) => {
    if (status === "correct") return;
    if (matched.includes(id)) return;
    if (faceUp.includes(id)) return;

    // HURRY RULE: two non-matching cards showing → flip them back, show the new card
    if (faceUp.length === 2) {
      clearHide();
      setFaceUp([id]);
      setFlipId(id);
      setNote(null);
      return;
    }

    if (faceUp.length === 0) {
      setFaceUp([id]);
      setFlipId(id);
      return;
    }

    // Second card of an attempt
    const firstId = faceUp[0];
    const c1 = cards.find((c) => c.id === firstId);
    const c2 = cards.find((c) => c.id === id);
    if (!c1 || !c2) return;

    setTries((t) => t + 1);
    setFaceUp([firstId, id]);
    setFlipId(id);

    if (isMatch(c1, c2)) {
      const nextMatched = [...matched, firstId, id];
      setMatched(nextMatched);
      setFaceUp([]);
      if (nextMatched.length >= cards.length) {
        setNote(null);
        setAnnounce("A pair!");
        correct();
      } else {
        const msg = MATCH_NOTES[nextMatched.length / 2 % MATCH_NOTES.length] ?? MATCH_NOTES[0];
        setNote(msg);
        setAnnounce("A pair!");
      }
    } else {
      setNote("Not a pair. Remember where they are!");
      setAnnounce("Not a pair.");
      hideTimer.current = setTimeout(() => {
        setFaceUp([]);
        hideTimer.current = null;
      }, 1000);
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)] ?? CHEERS[0],
          explanation: tries === 1 ? "You found them all in 1 try." : `You found them all in ${tries} tries.`,
        }
      : null;

  return (
    <BlockFrame prompt={prompt} listenText={prompt} hint={block.hint} feedback={feedback}>
      <div className="memory-block">
        <span className="memory-sr" role="status" aria-live="polite">
          {announce}
        </span>
        <p className="memory-progress">
          Pairs found: {pairsFound} of {nPairs}
          <span className="memory-tries">Tries: {tries}</span>
        </p>
        <div className="memory-grid">
          {cards.map((card, idx) => {
            const isMatched = matched.includes(card.id) || status === "correct";
            const isUp = isMatched || faceUp.includes(card.id);
            const long = card.text.length > 30;
            const n = idx + 1;
            const label = isMatched
              ? `Card ${n}: ${card.text}, matched`
              : isUp
                ? `Card ${n}: ${card.text}`
                : `Card ${n}, face down`;
            return (
              <button
                key={card.id}
                type="button"
                className={
                  "memory-card" +
                  (isMatched ? " good" : "") +
                  (isUp && !isMatched ? " memory-card-up" : "") +
                  (long ? " memory-card-long" : "")
                }
                aria-label={label}
                disabled={isMatched}
                onClick={() => tap(card.id)}
              >
                <span
                  className={
                    "memory-face memory-face-back" +
                    (isUp ? " memory-face-hide" : " memory-face-show")
                  }
                  aria-hidden={isUp}
                >
                  ?
                </span>
                <span
                  className={
                    "memory-face memory-face-front" +
                    (isUp ? " memory-face-show" : " memory-face-hide") +
                    (isUp && flipId === card.id && !isMatched ? " memory-face-flip" : "")
                  }
                  aria-hidden={!isUp}
                >
                  {card.text}
                </span>
              </button>
            );
          })}
        </div>
        {note && status !== "correct" ? <p className="memory-note">{note}</p> : null}
      </div>
    </BlockFrame>
  );
}
