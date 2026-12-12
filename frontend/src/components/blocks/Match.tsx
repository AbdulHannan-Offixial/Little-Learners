import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import type { MatchBlockV2 } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const STEP_YES = ["A match!", "Yes!", "Nice!"];
const FINISH = ["All matched!", "You matched them all!", "Great matching!", "Well done!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

type Side = "left" | "right";
type Sel = { side: Side; index: number };
type Flash = { left: number; right: number };

function shuffleIndices(n: number): number[] {
  const a = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** Two-column match; optional emoji on left (and on right after matched). */
export function Match({ block, onDone }: { block: MatchBlockV2; onDone: (ok?: boolean) => void }) {
  const pairs = block.pairs ?? [];
  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [matched, setMatched] = useState<number[]>([]);
  const [sel, setSel] = useState<Sel | null>(null);
  const [flash, setFlash] = useState<Flash | null>(null);
  const [stepMsg, setStepMsg] = useState<{ kind: "correct" | "wrong"; message: string } | null>(null);
  const [rightOrder] = useState(() => shuffleIndices(pairs.length));
  const stepYesRef = useRef(0);
  const flashTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (flashTimerRef.current !== null) clearTimeout(flashTimerRef.current);
    };
  }, []);

  if (pairs.length < 2) {
    return (
      <div className="card match-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const allShort = pairs.every((p) => p.left.length <= 14 && p.right.length <= 14);

  const tryPair = (a: number, b: number) => {
    if (a === b) {
      const next = [...matched, a];
      setMatched(next);
      setSel(null);
      setFlash(null);
      const msg = STEP_YES[stepYesRef.current % STEP_YES.length];
      stepYesRef.current += 1;
      setStepMsg({ kind: "correct", message: msg });
      if (next.length === pairs.length) correct();
    } else {
      wrong();
      setFlash({ left: a, right: b });
      setSel(null);
      setStepMsg({ kind: "wrong", message: "Not a match. Try again!" });
      if (flashTimerRef.current !== null) clearTimeout(flashTimerRef.current);
      flashTimerRef.current = setTimeout(() => {
        flashTimerRef.current = null;
        setFlash(null);
      }, 400);
    }
  };

  const tap = (side: Side, index: number) => {
    if (status === "correct" || matched.includes(index)) return;
    if (sel && sel.side === side && sel.index === index) {
      setSel(null);
      return;
    }
    if (sel && sel.side !== side) {
      const left = side === "left" ? index : sel.index;
      const right = side === "right" ? index : sel.index;
      tryPair(left, right);
      return;
    }
    setSel({ side, index });
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: FINISH[Math.min(Math.max(attempts - 1, 0), FINISH.length - 1)],
        }
      : stepMsg
        ? { kind: stepMsg.kind, message: stepMsg.message }
        : null;

  const renderEmoji = (emoji: string | undefined, show: boolean, longClass: string) => {
    if (!show || !emoji) return null;
    const long = emoji.length > 4;
    return (
      <span className={"match-emoji" + (long ? ` ${longClass}` : "")} aria-hidden="true">
        {emoji}
      </span>
    );
  };

  return (
    <BlockFrame prompt={block.prompt} listenText={block.prompt} hint={block.hint} feedback={feedback}>
      <p className="match-note">Tap a word on either side, then its match.</p>
      <div className={"match-board" + (allShort ? " match-board-short" : " match-board-stack")}>
        <div className="match-col" role="group" aria-label="Left words">
          {pairs.map((p, i) => {
            const done = matched.includes(i);
            const selected = sel?.side === "left" && sel.index === i;
            const flashing = !done && flash?.left === i;
            return (
              <motion.button
                key={`L${i}`}
                type="button"
                className={
                  "match-tile" +
                  (done ? " good" : "") +
                  (flashing ? " bad" : "") +
                  (selected ? " match-selected" : "")
                }
                aria-pressed={selected}
                whileTap={{ scale: 0.97 }}
                animate={flashing ? SHAKE : {}}
                disabled={status === "correct" || done}
                onClick={() => tap("left", i)}
              >
                {renderEmoji(p.emoji, true, "match-emoji-long")}
                <span className="match-tile-text">{p.left}</span>
              </motion.button>
            );
          })}
        </div>
        <div className="match-col" role="group" aria-label="Right words">
          {rightOrder.map((i) => {
            const p = pairs[i];
            const done = matched.includes(i);
            const selected = sel?.side === "right" && sel.index === i;
            const flashing = !done && flash?.right === i;
            return (
              <motion.button
                key={`R${i}`}
                type="button"
                className={
                  "match-tile" +
                  (done ? " good" : "") +
                  (flashing ? " bad" : "") +
                  (selected ? " match-selected" : "")
                }
                aria-pressed={selected}
                whileTap={{ scale: 0.97 }}
                animate={flashing ? SHAKE : {}}
                disabled={status === "correct" || done}
                onClick={() => tap("right", i)}
              >
                {renderEmoji(p.emoji, done, "match-emoji-long")}
                <span className="match-tile-text">{p.right}</span>
              </motion.button>
            );
          })}
        </div>
      </div>
    </BlockFrame>
  );
}
