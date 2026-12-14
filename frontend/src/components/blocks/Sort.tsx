import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import type { SortBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["All sorted!", "Great sorting!", "Everything in its place!", "Well done!"];
const YES = ["Yes, that fits!", "Right group!", "Nice!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

function shuffleIndices(n: number): number[] {
  const a = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** Tap an item, then tap its group; instant feedback per placement. */
export function Sort({ block, onDone }: { block: SortBlock; onDone: (ok?: boolean) => void }) {
  const buckets = block.buckets ?? [];
  const items = block.items ?? [];
  const n = items.length;
  const ready =
    buckets.length >= 2 &&
    n >= 2 &&
    items.every(
      (it) =>
        Number.isInteger(it.bucket) && it.bucket >= 0 && it.bucket < buckets.length,
    );

  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [order] = useState(() => shuffleIndices(n));
  const [placed, setPlaced] = useState<(number | null)[]>(() => Array.from({ length: n }, () => null));
  const [selected, setSelected] = useState<number | null>(null);
  const [flash, setFlash] = useState<number | null>(null);
  const [stepNote, setStepNote] = useState<string | null>(null);
  const [popId, setPopId] = useState<number | null>(null);
  const flashTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearFlashTimer = () => {
    if (flashTimer.current !== null) {
      clearTimeout(flashTimer.current);
      flashTimer.current = null;
    }
  };

  useEffect(() => () => clearFlashTimer(), []);

  if (!ready) {
    return (
      <div className="card sort-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const pool = order.filter((i) => placed[i] === null);
  const done = status === "correct";

  const selectItem = (dataIndex: number) => {
    if (done || placed[dataIndex] !== null) return;
    setSelected((s) => (s === dataIndex ? null : dataIndex));
  };

  const placeIn = (bucketIndex: number) => {
    if (done) return;
    if (selected === null) {
      setStepNote("First tap an item, then tap its group.");
      return;
    }
    const item = items[selected];
    if (!item || placed[selected] !== null) {
      setSelected(null);
      return;
    }
    if (item.bucket === bucketIndex) {
      const idx = selected;
      setPlaced((p) => {
        const next = [...p];
        next[idx] = bucketIndex;
        return next;
      });
      setSelected(null);
      setPopId(idx);
      // placed is still the previous state; count other unplaced items
      const left = placed.filter((v, i) => i !== idx && v === null).length;
      if (left === 0) {
        setStepNote(null);
        correct();
      } else {
        const found = placed.filter((v) => v !== null).length + 1;
        setStepNote(YES[(found - 1) % YES.length] ?? YES[0]);
      }
    } else {
      wrong();
      const idx = selected;
      setSelected(null);
      clearFlashTimer();
      setFlash(idx);
      setStepNote("That one does not go there. Try another group!");
      flashTimer.current = setTimeout(() => {
        setFlash(null);
        flashTimer.current = null;
      }, 450);
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)] ?? CHEERS[0],
          explanation: `${n} items sorted into ${buckets.length} groups.`,
        }
      : null;

  return (
    <BlockFrame prompt={block.prompt} listenText={block.prompt} hint={block.hint} feedback={feedback}>
      <div className="sort-block">
        <div className="sort-area">
          <p className="sort-area-title">Items</p>
          {pool.length === 0 ? (
            <p className="sort-pool-empty">All sorted!</p>
          ) : (
            <div className="sort-pool">
              {pool.map((dataIndex) => {
                const it = items[dataIndex];
                if (!it) return null;
                const isSel = selected === dataIndex;
                const isFlash = flash === dataIndex;
                const longEmoji = (it.emoji ?? "").length > 4;
                return (
                  <motion.button
                    key={dataIndex}
                    type="button"
                    className={
                      "sort-item" +
                      (isSel ? " sort-item-sel" : "") +
                      (isFlash ? " bad" : "")
                    }
                    aria-pressed={isSel}
                    whileTap={{ scale: 0.95 }}
                    animate={isFlash ? SHAKE : {}}
                    disabled={done}
                    onClick={() => selectItem(dataIndex)}
                  >
                    {it.emoji ? (
                      <span className={"sort-item-emoji" + (longEmoji ? " sort-emoji-long" : "")} aria-hidden="true">
                        {it.emoji}
                      </span>
                    ) : null}
                    <span className="sort-item-text">{it.text}</span>
                  </motion.button>
                );
              })}
            </div>
          )}
        </div>

        <div className="sort-area">
          <p className="sort-area-title">Groups</p>
          <div className="sort-groups">
            {buckets.map((b, bi) => {
              const inBucket = items
                .map((it, i) => ({ it, i }))
                .filter(({ i }) => placed[i] === bi);
              const longEmoji = (b.emoji ?? "").length > 4;
              return (
                <div key={bi} className="sort-group-wrap">
                  <button
                    type="button"
                    className="sort-group"
                    aria-label={`Group ${b.name}, ${inBucket.length} items placed. Tap to put the selected item here.`}
                    disabled={done}
                    onClick={() => placeIn(bi)}
                  >
                    <span className={"sort-group-emoji" + (longEmoji ? " sort-emoji-long" : "")} aria-hidden="true">
                      {b.emoji}
                    </span>
                    <span className="sort-group-name">{b.name}</span>
                  </button>
                  <div className="sort-chips">
                    {inBucket.map(({ it, i }) => (
                      <span
                        key={i}
                        className={"sort-chip good" + (popId === i ? " sort-chip-pop" : "")}
                      >
                        {it.emoji ? (
                          <span className="sort-chip-emoji" aria-hidden="true">
                            {it.emoji}
                          </span>
                        ) : null}
                        <span className="sort-chip-text">{it.text}</span>
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {stepNote && status !== "correct" ? <p className="sort-note">{stepNote}</p> : null}
      </div>
    </BlockFrame>
  );
}
