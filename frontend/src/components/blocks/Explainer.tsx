import { useEffect, useState } from "react";
import type { ExplainerBlockV2 } from "../../typesV2";
import { resolveAnimation } from "../../lib/animations";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["You've seen it all!", "That's the whole story!", "Now you know!", "Well done!"];

/** Step-by-step explainer with optional CSS stage animation; finishes with onDone(true). */
export function Explainer({ block, onDone }: { block: ExplainerBlockV2; onDone: (ok?: boolean) => void }) {
  const steps = block.steps ?? [];
  const ready = steps.length > 0;
  const style = resolveAnimation(block.animation);

  const { status, correct } = useBlockState(onDone);
  const [revealed, setRevealed] = useState(() => (ready ? 1 : 0));

  useEffect(() => {
    if (!ready) return;
    if (revealed >= steps.length) correct();
  }, [ready, revealed, steps.length, correct]);

  if (!ready) {
    return (
      <div className="card exp-empty">
        <p className="story">This activity is not ready yet.</p>
      </div>
    );
  }

  const total = steps.length;
  const done = revealed >= total;
  const listenText = [block.title, ...steps.slice(0, revealed).map((s) => s.text)].join(". ");
  const feedback = done
    ? {
        kind: "correct" as const,
        message: CHEERS[total % 4] ?? CHEERS[0],
      }
    : null;

  const next = () => {
    if (status === "correct" || revealed >= total) return;
    setRevealed((r) => Math.min(r + 1, total));
  };

  const stepRow = (s: { emoji: string; text: string }, i: number, newest: boolean) => {
    const longEmoji = (s.emoji ?? "").length > 4;
    return (
      <div
        key={i}
        className={
          "exp-step" +
          (newest ? " exp-step-new" : "") +
          (style === "flow_arrows" ? " exp-step-flow" : "")
        }
      >
        <span className="exp-num" aria-hidden="true">
          {i + 1}
        </span>
        <span className={"exp-emoji" + (longEmoji ? " exp-emoji-long" : "")} aria-hidden="true">
          {s.emoji}
        </span>
        <span className="exp-text">{s.text}</span>
      </div>
    );
  };

  const shown = steps.slice(0, revealed);

  return (
    <BlockFrame prompt={block.title} listenText={listenText} hint={block.hint} feedback={feedback}>
      <div className={"exp-block exp-" + style}>
        {style === "count_up" ? (
          <div className="exp-stage exp-count-stage" aria-hidden="true">
            <p className="exp-count-label">
              {revealed} of {total}
            </p>
            <p className="exp-count-big">{revealed}</p>
            <div className="exp-count-emojis">
              {shown.map((s, i) => (
                <span
                  key={i}
                  className={
                    "exp-count-emoji" +
                    ((s.emoji ?? "").length > 4 ? " exp-emoji-long" : "") +
                    (i === revealed - 1 ? " exp-pop" : "")
                  }
                >
                  {s.emoji}
                </span>
              ))}
            </div>
          </div>
        ) : null}

        {style === "number_line_hop" ? (
          <div className="exp-stage exp-hop-stage" aria-hidden="true">
            <div className="exp-hop-dots">
              {steps.map((_, i) => (
                <span
                  key={i}
                  className={"exp-hop-dot" + (i < revealed ? " exp-hop-dot-on" : "")}
                />
              ))}
            </div>
            <div className="exp-hop-rail">
              <span
                className={
                  "exp-hopper" +
                  ((steps[revealed - 1]?.emoji ?? "").length > 4 ? " exp-emoji-long" : "")
                }
                style={{
                  width: `${100 / total}%`,
                  marginInlineStart: `${((revealed - 1) / total) * 100}%`,
                }}
              >
                {steps[revealed - 1]?.emoji}
              </span>
            </div>
          </div>
        ) : null}

        <div className="exp-live" aria-live="polite">
          {style === "flow_arrows" ? (
            <div className="exp-flow">
              {shown.map((s, i) => (
                <div key={i} className="exp-flow-item">
                  {i > 0 ? (
                    <span className="exp-flow-arrow" aria-hidden="true">
                      <span className="exp-flow-arrow-col">↓</span>
                      <span className="exp-flow-arrow-row">→</span>
                    </span>
                  ) : null}
                  {stepRow(s, i, i === revealed - 1)}
                </div>
              ))}
            </div>
          ) : (
            <div className="exp-steps">
              {shown.map((s, i) => stepRow(s, i, i === revealed - 1))}
            </div>
          )}
        </div>

        {!done ? (
          <button
            type="button"
            className="btn exp-next"
            aria-label={`Show step ${revealed + 1} of ${total}`}
            onClick={next}
          >
            Next step
          </button>
        ) : null}
      </div>
    </BlockFrame>
  );
}
