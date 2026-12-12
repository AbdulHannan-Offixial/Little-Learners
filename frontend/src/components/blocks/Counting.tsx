import { useState } from "react";
import { motion } from "motion/react";
import type { CountingBlockV2 } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

/** Tap each emoji once; finishes with onDone(true) when all are counted (cannot fail). */
export function Counting({ block, onDone }: { block: CountingBlockV2; onDone: (ok?: boolean) => void }) {
  const count = block.count;
  const emoji = block.emoji ?? "";
  const ready = Number.isInteger(count) && count >= 1 && count <= 20 && emoji.length > 0;

  const { status, attempts, correct } = useBlockState(onDone);
  const [tapped, setTapped] = useState<number[]>([]);

  if (!ready) {
    return (
      <div className="card counting-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const cheers = [`That's ${count}!`, `You counted them all: ${count}!`, "Great counting!", "Well done!"];

  const tap = (i: number) => {
    if (status === "correct" || tapped.includes(i)) return;
    const next = [...tapped, i];
    setTapped(next);
    if (next.length === count) correct();
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: cheers[Math.min(Math.max(attempts - 1, 0), cheers.length - 1)] ?? cheers[0],
        }
      : null;

  const longEmoji = emoji.length > 4;

  return (
    <BlockFrame prompt={block.prompt} listenText={block.prompt} hint={block.hint} feedback={feedback}>
      <div className="counting-block">
        <p className="counting-progress">
          Counted: {tapped.length} of {count}
        </p>
        <div className="counting-row">
          {Array.from({ length: count }, (_, i) => {
            const on = tapped.includes(i);
            return (
              <motion.button
                key={i}
                type="button"
                className={"counting-item" + (on ? " counting-item-on" : "")}
                whileTap={{ scale: 0.9 }}
                aria-label={`Item ${i + 1}`}
                aria-pressed={on}
                disabled={status === "correct"}
                onClick={() => tap(i)}
              >
                <span className={"counting-emoji" + (longEmoji ? " counting-emoji-long" : "")} aria-hidden="true">
                  {emoji}
                </span>
                {on ? <span className="counting-num">{tapped.indexOf(i) + 1}</span> : null}
              </motion.button>
            );
          })}
        </div>
      </div>
    </BlockFrame>
  );
}
