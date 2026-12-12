import { useState } from "react";
import { motion } from "motion/react";
import type { NumberLineBlockV2 } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const SHAKE = { x: [0, -8, 8, -8, 0] };

/** Frog hops along a number line; first-try correctness scores via useBlockState. */
export function NumberLine({ block, onDone }: { block: NumberLineBlockV2; onDone: (ok?: boolean) => void }) {
  const { min, max, start, target } = block;
  const ints =
    Number.isInteger(min) &&
    Number.isInteger(max) &&
    Number.isInteger(start) &&
    Number.isInteger(target);
  const ready =
    ints &&
    min < max &&
    max - min <= 20 &&
    start >= min &&
    start <= max &&
    target >= min &&
    target <= max;

  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [at, setAt] = useState(() => (Number.isInteger(start) ? start : 0));
  const [bad, setBad] = useState<number[]>([]);

  if (!ready) {
    return (
      <div className="card nline-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const cheers = [`Yes, ${target}!`, `You found ${target}!`, "Great jumping!", "Well done!"];
  const nums = Array.from({ length: max - min + 1 }, (_, k) => min + k);

  const pick = (n: number) => {
    if (status === "correct" || bad.includes(n)) return;
    setAt(n);
    if (n === target) {
      correct();
    } else {
      setBad((b) => (b.includes(n) ? b : [...b, n]));
      wrong();
    }
  };

  const lastWrong = bad.length > 0 ? bad[bad.length - 1] : null;
  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: cheers[Math.min(Math.max(attempts - 1, 0), cheers.length - 1)] ?? cheers[0],
        }
      : status === "wrong" && lastWrong !== null
        ? {
            kind: "wrong" as const,
            message: "Not quite. Try another number!",
            explanation: target > lastWrong ? "Try a bigger number." : "Try a smaller number.",
          }
        : null;

  return (
    <BlockFrame prompt={block.prompt} listenText={block.prompt} hint={block.hint} feedback={feedback}>
      <div className="nline-block">
        <div className="nline-ticks">
          {nums.map((n) => {
            const isGood = status === "correct" && n === target;
            const isBad = bad.includes(n);
            return (
              <motion.button
                key={n}
                type="button"
                className={"nline-tick" + (isGood ? " good" : "") + (isBad ? " bad" : "")}
                aria-label={`Number ${n}`}
                whileTap={{ scale: 0.95 }}
                animate={isBad ? SHAKE : {}}
                disabled={status === "correct" || isBad}
                onClick={() => pick(n)}
              >
                {n === at ? (
                  <motion.span layoutId="frog" className="nline-frog">
                    🐸
                  </motion.span>
                ) : null}
                <span className="nline-tick-num">{n}</span>
              </motion.button>
            );
          })}
        </div>
      </div>
    </BlockFrame>
  );
}
