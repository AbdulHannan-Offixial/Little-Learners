import { useState } from "react";
import type { MistakeBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["Great spotting!", "You found it!", "Sharp eyes!", "Well done!"];

/** Spot the one mistaken line; line order is kept as given. */
export function Mistake({ block, onDone }: { block: MistakeBlock; onDone: (ok?: boolean) => void }) {
  const items = block.items ?? [];
  const wrong = block.wrong;
  const validWrong = Number.isInteger(wrong) && wrong >= 0 && wrong < items.length;
  const { status, attempts, wrong: markWrong, correct } = useBlockState(onDone);
  const [fine, setFine] = useState<number[]>([]);

  if (items.length < 2 || !validWrong) {
    return (
      <div className="card mistake-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const listenText = [block.prompt, ...items].join(". ");

  const pick = (i: number) => {
    if (status === "correct" || fine.includes(i)) return;
    if (i === wrong) correct();
    else {
      setFine((f) => [...f, i]);
      markWrong();
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)],
          explanation: block.explanation,
        }
      : status === "wrong"
        ? { kind: "wrong" as const, message: "That line is fine. Look again!" }
        : null;

  return (
    <BlockFrame prompt={block.prompt} listenText={listenText} hint={block.hint} feedback={feedback}>
      <div className="mistake-lines">
        {items.map((text, i) => {
          const isMistake = status === "correct" && i === wrong;
          const isFine = fine.includes(i);
          return (
            <button
              key={i}
              type="button"
              className={
                "mistake-line" +
                (isMistake ? " good mistake-line-found" : "") +
                (isFine ? " mistake-line-fine" : "")
              }
              aria-label={`Line ${i + 1}: ${text}`}
              disabled={status === "correct" || isFine}
              onClick={() => pick(i)}
            >
              <span className="mistake-num" aria-hidden="true">{i + 1}</span>
              <span className="mistake-text">
                <span className="mistake-text-body">{text}</span>
                {isFine && <span className="mistake-tag">✔ This line is fine</span>}
                {isMistake && <span className="mistake-tag">Mistake found</span>}
              </span>
            </button>
          );
        })}
      </div>
      {status === "correct" && (
        <div className="mistake-fix">
          <div className="mistake-fix-row">
            <span className="mistake-fix-label">Before</span>
            <span className="mistake-fix-before">{items[wrong]}</span>
          </div>
          <div className="mistake-fix-row">
            <span className="mistake-fix-label">Fixed version</span>
            <span className="mistake-fix-after">{block.fix}</span>
          </div>
        </div>
      )}
    </BlockFrame>
  );
}
