import { useState } from "react";
import { motion } from "motion/react";
import type { TapBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["Yes! That's the one!", "Nice one!", "You found it!", "Spot on!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

function shuffleIndices(n: number): number[] {
  const a = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** Tap the single correct tile; order is shuffled once per mount. */
export function Tap({ block, onDone }: { block: TapBlock; onDone: (ok?: boolean) => void }) {
  const items = block.items ?? [];
  const correctCount = items.filter((it) => it.correct).length;
  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [bad, setBad] = useState<number[]>([]);
  const [order] = useState(() => shuffleIndices(items.length));

  if (items.length < 2 || correctCount === 0) {
    return (
      <div className="card tap-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const pick = (dataIndex: number) => {
    if (status === "correct" || bad.includes(dataIndex)) return;
    if (items[dataIndex]?.correct) correct();
    else {
      setBad((b) => [...b, dataIndex]);
      wrong();
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)],
        }
      : status === "wrong"
        ? { kind: "wrong" as const, message: "Not quite. Try another one!" }
        : null;

  return (
    <BlockFrame prompt={block.prompt} listenText={block.prompt} hint={block.hint} feedback={feedback}>
      <div className="tap-grid">
        {order.map((dataIndex) => {
          const it = items[dataIndex];
          if (!it) return null;
          const isGood = status === "correct" && it.correct;
          const isBad = bad.includes(dataIndex);
          const longEmoji = it.emoji.length > 4;
          return (
            <motion.button
              key={dataIndex}
              type="button"
              className={"tap-tile" + (isGood ? " good" : "") + (isBad ? " bad" : "")}
              aria-label={it.label}
              whileTap={{ scale: 0.95 }}
              animate={isBad ? SHAKE : {}}
              disabled={status === "correct" || isBad}
              onClick={() => pick(dataIndex)}
            >
              <span className={"tap-emoji" + (longEmoji ? " tap-emoji-long" : "")} aria-hidden="true">{it.emoji}</span>
              <span className="tap-label">{it.label}</span>
            </motion.button>
          );
        })}
      </div>
    </BlockFrame>
  );
}
