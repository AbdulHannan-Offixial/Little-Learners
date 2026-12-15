import { useState } from "react";

/** Optional hint reveal; renders nothing when hint is empty. */
export function HintButton({ hint, onReveal }: { hint?: string; onReveal?: () => void }) {
  const [open, setOpen] = useState(false);
  if (!hint) return null;

  const reveal = () => {
    if (!open) {
      setOpen(true);
      onReveal?.();
    }
  };

  return (
    <div className="shell-hint">
      {!open ? (
        <button type="button" className="shell-hint-btn" onClick={reveal}>
          Need a hint?
        </button>
      ) : (
        <p className="shell-hint-text">{hint}</p>
      )}
    </div>
  );
}
