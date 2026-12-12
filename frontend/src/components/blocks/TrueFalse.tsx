import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import type { TrueFalseBlock } from "../../typesV2";
import { BlockFrame } from "../shell/BlockFrame";
import { useBlockState } from "../shell/useBlockState";

const CHEERS = ["Yes! That's right!", "Nice one!", "You got it!", "Spot on!"];
const SHAKE = { x: [0, -8, 8, -8, 0] };

type Statement = TrueFalseBlock["statements"][number];

function StatementView({
  statement,
  hint,
  isLast,
  onCorrect,
  onNext,
}: {
  statement: Statement;
  hint?: string;
  isLast: boolean;
  onCorrect: (firstTry: boolean) => void;
  onNext: () => void;
}) {
  const { status, attempts, wrong, correct } = useBlockState(onCorrect);
  const [bad, setBad] = useState<boolean[]>([]);
  const nextRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (status === "correct" && !isLast) nextRef.current?.focus();
  }, [status, isLast]);

  const pick = (value: boolean) => {
    if (status === "correct" || bad.includes(value)) return;
    if (value === statement.answer) correct();
    else {
      setBad((b) => [...b, value]);
      wrong();
    }
  };

  const feedback =
    status === "correct"
      ? {
          kind: "correct" as const,
          message: CHEERS[Math.min(Math.max(attempts - 1, 0), CHEERS.length - 1)],
          explanation: statement.explanation,
        }
      : status === "wrong"
        ? { kind: "wrong" as const, message: "Not quite. Think again!" }
        : null;

  return (
    <>
      <BlockFrame prompt={statement.text} listenText={statement.text} hint={hint} feedback={feedback}>
        <div className="tf-answers">
          {([true, false] as const).map((value) => {
            const label = value ? "✔ True" : "✘ False";
            const isRight = status === "correct" && value === statement.answer;
            const isBad = bad.includes(value);
            return (
              <motion.button
                key={String(value)}
                type="button"
                className={"tf-answer opt" + (isRight ? " good" : "") + (isBad ? " bad" : "")}
                whileTap={{ scale: 0.95 }}
                animate={isBad ? SHAKE : {}}
                disabled={status === "correct" || isBad}
                onClick={() => pick(value)}
              >
                {label}
              </motion.button>
            );
          })}
        </div>
      </BlockFrame>
      {status === "correct" && !isLast && (
        <button ref={nextRef} type="button" className="tf-next btn" onClick={onNext}>
          Next statement
        </button>
      )}
    </>
  );
}

/** One-at-a-time true/false statements; onDone only after the last correct answer. */
export function TrueFalse({ block, onDone }: { block: TrueFalseBlock; onDone: (ok?: boolean) => void }) {
  const statements = block.statements ?? [];
  const [index, setIndex] = useState(0);
  const allFirstTryRef = useRef(true);
  const finishedRef = useRef(false);

  if (!statements.length) {
    return (
      <div className="card tf-empty">
        <p className="story">There are no statements to check in this activity.</p>
      </div>
    );
  }

  const n = statements.length;
  const current = Math.min(index, n - 1);

  return (
    <div className="tf-block">
      <div className="tf-progress" aria-label={`Statement ${current + 1} of ${n}`}>
        <span className="tf-progress-label">Statement {current + 1} of {n}</span>
        <div className="tf-dots" aria-hidden="true">
          {statements.map((_, i) => (
            <span key={i} className={"tf-dot" + (i < current ? " on" : "")} />
          ))}
        </div>
      </div>
      <StatementView
        key={current}
        statement={statements[current]}
        hint={block.hint}
        isLast={current === n - 1}
        onCorrect={(firstTry) => {
          if (!firstTry) allFirstTryRef.current = false;
          if (current === n - 1 && !finishedRef.current) {
            finishedRef.current = true;
            onDone(allFirstTryRef.current);
          }
        }}
        onNext={() => setIndex((i) => Math.min(i + 1, n - 1))}
      />
    </div>
  );
}
