import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import type { GroupsBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["Yes! That's right!", "Great counting!", "You got it!", "Well done!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

/** Tap-to-fill group boxes, then pick how many in all. */
export function Groups({ block, onDone }: { block: GroupsBlock; onDone: (ok?: boolean) => void }) {
  const groups = block.groups;
  const perGroup = block.per_group;
  const choices = block.choices ?? [];
  const emoji = block.emoji ?? "";
  const total = groups * perGroup;

  const ready =
    Number.isInteger(groups) &&
    groups >= 1 &&
    Number.isInteger(perGroup) &&
    perGroup >= 1 &&
    choices.length >= 2 &&
    choices.includes(total);

  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [counts, setCounts] = useState<number[]>(() =>
    Array.from({ length: Number.isInteger(groups) && groups >= 1 ? groups : 0 }, () => 0),
  );
  const [bad, setBad] = useState<number[]>([]);
  const [pop, setPop] = useState<{ box: number; slot: number } | null>(null);
  const firstChoiceRef = useRef<HTMLButtonElement | null>(null);

  const allFull = ready && counts.length === groups && counts.every((c) => c === perGroup);
  const fullCount = ready ? counts.filter((c) => c === perGroup).length : 0;

  useEffect(() => {
    if (!allFull) return;
    const el = firstChoiceRef.current;
    if (!el) return;
    const reduce =
      typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth" });
  }, [allFull]);

  if (!ready) {
    return (
      <div className="card groups-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const addOne = (box: number) => {
    if (status === "correct" || counts[box] >= perGroup) return;
    const nextSlot = counts[box];
    setCounts((c) => {
      const next = [...c];
      next[box] = next[box] + 1;
      return next;
    });
    setPop({ box, slot: nextSlot });
  };

  const removeOne = (box: number) => {
    if (status === "correct" || counts[box] <= 0) return;
    setCounts((c) => {
      const next = [...c];
      next[box] = next[box] - 1;
      return next;
    });
    setPop(null);
  };

  const pick = (choice: number) => {
    if (status === "correct" || bad.includes(choice)) return;
    if (choice === total) {
      correct();
    } else {
      setBad((b) => (b.includes(choice) ? b : [...b, choice]));
      wrong();
    }
  };

  const groupWord = groups === 1 ? "group" : "groups";
  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)] ?? CHEERS[0],
          explanation: `${groups} ${groupWord} of ${perGroup} make ${total} in all (${groups} × ${perGroup} = ${total}).`,
        }
      : status === "wrong"
        ? {
            kind: "wrong" as const,
            message: "Not quite. Count them all and try again!",
          }
        : null;

  const longEmoji = emoji.length > 4;
  const listenText = `${block.prompt} How many in all?`;

  return (
    <BlockFrame prompt={block.prompt} listenText={listenText} hint={block.hint} feedback={feedback}>
      <div className="groups-block">
        <p className="groups-progress">
          Boxes full: {fullCount} of {groups}
        </p>

        <div className="groups-grid">
          {counts.map((count, box) => {
            const isFull = count === perGroup;
            return (
              <div key={box} className={"groups-box" + (isFull ? " groups-box-full" : "")}>
                <button
                  type="button"
                  className="groups-add"
                  aria-label={`Box ${box + 1}: ${count} of ${perGroup}. Tap to add one.`}
                  disabled={status === "correct" || isFull}
                  onClick={() => addOne(box)}
                >
                  <div className="groups-slots">
                    {Array.from({ length: perGroup }, (_, slot) => {
                      const filled = slot < count;
                      const justAdded = pop?.box === box && pop.slot === slot;
                      return (
                        <span
                          key={slot}
                          className={
                            "groups-slot" +
                            (filled ? " groups-slot-filled" : " groups-slot-empty") +
                            (justAdded ? " groups-slot-pop" : "")
                          }
                          aria-hidden="true"
                        >
                          {filled ? (
                            <span className={"groups-emoji" + (longEmoji ? " groups-emoji-long" : "")}>
                              {emoji}
                            </span>
                          ) : null}
                        </span>
                      );
                    })}
                  </div>
                  <span className="groups-cap">
                    {count} of {perGroup}
                  </span>
                </button>
                {isFull ? <span className="groups-full-tag">✔ full</span> : null}
                {count > 0 && status !== "correct" ? (
                  <button
                    type="button"
                    className="groups-remove"
                    aria-label={`Remove one from box ${box + 1}`}
                    onClick={() => removeOne(box)}
                  >
                    Remove one
                  </button>
                ) : null}
              </div>
            );
          })}
        </div>

        {allFull ? (
          <div className="groups-step2">
            <h3 className="groups-step2-title">How many in all?</h3>
            <div className="groups-choices">
              {choices.map((choice, i) => {
                const isGood = status === "correct" && choice === total;
                const isBad = bad.includes(choice);
                return (
                  <motion.button
                    key={`${choice}-${i}`}
                    ref={i === 0 ? firstChoiceRef : undefined}
                    type="button"
                    className={"opt groups-choice" + (isGood ? " good" : "") + (isBad ? " bad" : "")}
                    whileTap={{ scale: 0.95 }}
                    animate={isBad ? SHAKE : {}}
                    disabled={status === "correct" || isBad}
                    onClick={() => pick(choice)}
                  >
                    {choice}
                  </motion.button>
                );
              })}
            </div>
          </div>
        ) : null}
      </div>
    </BlockFrame>
  );
}
