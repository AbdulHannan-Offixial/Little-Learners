import type { ReactNode } from "react";
import { Feedback } from "./Feedback";
import { HintButton } from "./HintButton";
import { Listen } from "./Listen";

type FeedbackProp = { kind: "correct" | "wrong"; message: string; explanation?: string } | null;

/** Shared layout shell: prompt, body, feedback, footer (hint + listen). */
export function BlockFrame({
  prompt,
  listenText,
  hint,
  onHintReveal,
  feedback,
  children,
}: {
  prompt?: string;
  listenText?: string;
  hint?: string;
  onHintReveal?: () => void;
  feedback?: FeedbackProp;
  children: ReactNode;
}) {
  return (
    <div className="card block-frame">
      {prompt ? <h2 className="block-prompt">{prompt}</h2> : null}
      <div className="block-body">{children}</div>
      {feedback ? (
        <Feedback kind={feedback.kind} message={feedback.message} explanation={feedback.explanation} />
      ) : null}
      {(hint || listenText) ? (
        <div className="block-footer">
          <HintButton hint={hint} onReveal={onHintReveal} />
          {listenText ? <Listen text={listenText} /> : null}
        </div>
      ) : null}
    </div>
  );
}
