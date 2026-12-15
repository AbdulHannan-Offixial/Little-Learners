import { useState } from "react";
import { motion } from "motion/react";
import type { ScenarioBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["Good choice!", "That's a kind thing to do!", "Nice thinking!", "Well done!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

function shuffleIndices(n: number): number[] {
  const a = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** Situation + stacked choices; any good choice completes the block. */
export function Scenario({ block, onDone }: { block: ScenarioBlock; onDone: (ok?: boolean) => void }) {
  const choices = block.choices ?? [];
  const goodCount = choices.filter((c) => c.good).length;
  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [bad, setBad] = useState<number[]>([]);
  const [pickedBad, setPickedBad] = useState<number | null>(null);
  const [pickedGood, setPickedGood] = useState<number | null>(null);
  const [order] = useState(() => shuffleIndices(choices.length));

  if (choices.length < 2 || goodCount === 0) {
    return (
      <div className="card scenario-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const pick = (dataIndex: number) => {
    if (status === "correct" || bad.includes(dataIndex)) return;
    const choice = choices[dataIndex];
    if (!choice) return;
    if (choice.good) {
      setPickedGood(dataIndex);
      correct();
    } else {
      setBad((b) => [...b, dataIndex]);
      setPickedBad(dataIndex);
      wrong();
    }
  };

  const feedback =
    status === "correct" && pickedGood !== null
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)],
          explanation: choices[pickedGood]?.feedback,
        }
      : status === "wrong" && pickedBad !== null
        ? {
            kind: "wrong" as const,
            message: "Not the best choice. Try another!",
            explanation: choices[pickedBad]?.feedback,
          }
        : null;

  const longEmoji = (block.emoji ?? "").length > 4;

  return (
    <BlockFrame prompt={block.situation} listenText={block.situation} hint={block.hint} feedback={feedback}>
      <div className="scenario-emoji-wrap" aria-hidden="true">
        <span className={"scenario-emoji" + (longEmoji ? " scenario-emoji-long" : "")}>{block.emoji}</span>
      </div>
      <div className="scenario-choices opts">
        {order.map((dataIndex) => {
          const c = choices[dataIndex];
          if (!c) return null;
          const isGood = status === "correct" && dataIndex === pickedGood;
          const isBad = bad.includes(dataIndex);
          return (
            <motion.button
              key={dataIndex}
              type="button"
              className={"opt scenario-choice" + (isGood ? " good" : "") + (isBad ? " bad" : "")}
              whileTap={{ scale: 0.95 }}
              animate={isBad ? SHAKE : {}}
              disabled={status === "correct" || isBad}
              onClick={() => pick(dataIndex)}
            >
              {c.text}
            </motion.button>
          );
        })}
      </div>
    </BlockFrame>
  );
}
