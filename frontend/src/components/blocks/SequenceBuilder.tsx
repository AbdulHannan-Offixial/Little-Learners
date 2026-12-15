import { useState } from "react";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";
import { checkOrder, shuffleDifferent } from "../../lib/sequence";

type Item = { label: string; emoji?: string };

/** Shared tap-to-place sequence UI used by Order (and later Sentence). */
export function SequenceBuilder({
  prompt,
  listenText,
  doneListenText,
  hint,
  items,
  layout,
  checkLabel,
  cheers,
  onDone,
}: {
  prompt: string;
  listenText?: string;
  /** After a correct answer, Listen reads this instead (e.g. the finished sentence). */
  doneListenText?: string;
  hint?: string;
  items: Item[];
  layout: "list" | "inline";
  checkLabel: string;
  cheers: string[];
  onDone: (ok?: boolean) => void;
}) {
  const labels = items.map((it) => it.label);
  const n = items.length;
  const distinct = new Set(labels).size;

  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [order] = useState(() => shuffleDifferent(labels));
  const [slots, setSlots] = useState<(number | null)[]>(() => Array.from({ length: n }, () => null));
  const [locked, setLocked] = useState<boolean[]>(() => Array.from({ length: n }, () => false));
  const [active, setActive] = useState<number | null>(null);
  const [stepFeedback, setStepFeedback] = useState<{ kind: "wrong"; message: string } | null>(null);

  if (n < 2 || distinct < 2) {
    return (
      <div className="card seq-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const placed = new Set(slots.filter((x): x is number => x !== null));
  const pool = order.filter((i) => !placed.has(i));
  const allFilled = slots.every((s) => s !== null);

  const place = (slotIdx: number, dataIdx: number) => {
    if (locked[slotIdx] || slots[slotIdx] !== null) return;
    setSlots((s) => {
      const next = [...s];
      next[slotIdx] = dataIdx;
      return next;
    });
    setActive(null);
  };

  const onPoolTap = (dataIdx: number) => {
    if (status === "correct") return;
    const target =
      active !== null && slots[active] === null && !locked[active]
        ? active
        : slots.findIndex((v, i) => v === null && !locked[i]);
    if (target < 0) return;
    place(target, dataIdx);
  };

  const onSlotTap = (slotIdx: number) => {
    if (status === "correct" || locked[slotIdx]) return;
    if (slots[slotIdx] !== null) {
      setSlots((s) => {
        const next = [...s];
        next[slotIdx] = null;
        return next;
      });
      setActive(null);
      return;
    }
    setActive((a) => (a === slotIdx ? null : slotIdx));
  };

  const onCheck = () => {
    if (status === "correct" || !allFilled) return;
    const results = checkOrder(slots, labels);
    const k = results.filter(Boolean).length;
    if (k === n) {
      setLocked(Array.from({ length: n }, () => true));
      setActive(null);
      setStepFeedback(null);
      correct();
    } else {
      wrong();
      setLocked(results);
      setSlots((s) => s.map((v, i) => (results[i] ? v : null)));
      setActive(null);
      setStepFeedback({
        kind: "wrong",
        message: k === 0 ? "Not quite yet. Keep trying!" : `${k} of ${n} in the right place. Try again!`,
      });
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: cheers[Math.min(Math.max(attempts - 1, 0), cheers.length - 1)] ?? cheers[0],
        }
      : stepFeedback
        ? { kind: stepFeedback.kind, message: stepFeedback.message }
        : null;

  const tile = (dataIdx: number, extraClass = "") => {
    const it = items[dataIdx];
    return (
      <span className={"seq-tile-inner" + extraClass}>
        {it.emoji ? (
          <span className={"seq-emoji" + (it.emoji.length > 4 ? " seq-emoji-long" : "")} aria-hidden="true">
            {it.emoji}
          </span>
        ) : null}
        <span className="seq-label">{it.label}</span>
      </span>
    );
  };

  const frameListen =
    status === "correct" && doneListenText ? doneListenText : (listenText ?? prompt);

  return (
    <BlockFrame prompt={prompt} listenText={frameListen} hint={hint} feedback={feedback}>
      <div className={"seq-builder seq-" + layout}>
        <div className="seq-area">
          <p className="seq-area-title">Your order</p>
          <div className="seq-slots">
            {slots.map((dataIdx, slotIdx) => {
              const isLocked = locked[slotIdx];
              const isActive = active === slotIdx;
              const label =
                dataIdx === null
                  ? `Position ${slotIdx + 1}: empty`
                  : `Position ${slotIdx + 1}: ${items[dataIdx].label}`;
              return (
                <button
                  key={slotIdx}
                  type="button"
                  className={
                    "seq-slot" +
                    (dataIdx === null ? " seq-slot-empty" : "") +
                    (isLocked ? " good" : "") +
                    (isActive ? " seq-slot-active" : "")
                  }
                  aria-label={label}
                  disabled={status === "correct" || isLocked}
                  onClick={() => onSlotTap(slotIdx)}
                >
                  <span className="seq-num" aria-hidden="true">{slotIdx + 1}</span>
                  {dataIdx === null ? (
                    <span className="seq-slot-placeholder"> </span>
                  ) : (
                    tile(dataIdx)
                  )}
                </button>
              );
            })}
          </div>
        </div>

        <div className="seq-area">
          <p className="seq-area-title">Steps</p>
          {pool.length === 0 ? (
            <p className="seq-pool-empty">All placed. Tap Check!</p>
          ) : (
            <div className="seq-pool">
              {pool.map((dataIdx) => (
                <button
                  key={dataIdx}
                  type="button"
                  className="seq-pool-tile"
                  disabled={status === "correct"}
                  onClick={() => onPoolTap(dataIdx)}
                >
                  {tile(dataIdx)}
                </button>
              ))}
            </div>
          )}
        </div>

        <button
          type="button"
          className="btn seq-check"
          disabled={status === "correct" || !allFilled}
          onClick={onCheck}
        >
          {checkLabel}
        </button>
      </div>
    </BlockFrame>
  );
}
