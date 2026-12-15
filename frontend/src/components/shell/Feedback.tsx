import { Mascot } from "./Mascot";

/** Gentle correct / wrong banner with mascot; uses soft tint for wrong, not a full-card flash. */
export function Feedback({
  kind,
  message,
  explanation,
}: {
  kind: "correct" | "wrong";
  message: string;
  explanation?: string;
}) {
  return (
    <div className={`shell-feedback shell-feedback-${kind}`} role="status" aria-live="polite">
      <Mascot mood={kind === "correct" ? "happy" : "oops"} size="sm" />
      <div className="shell-feedback-body">
        <p className="shell-feedback-msg">{message}</p>
        {explanation ? <p className="shell-feedback-explain">{explanation}</p> : null}
      </div>
    </div>
  );
}
