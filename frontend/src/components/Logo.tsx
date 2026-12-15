import { useEffect, useId, useRef, useState } from "react";

type Size = "sm" | "md" | "lg" | number;

type Props = {
  size?: Size;
  wordmark?: boolean;
  interactive?: boolean;
};

const PX: Record<"sm" | "md" | "lg", number> = { sm: 36, md: 44, lg: 88 };

/** Original Little Learners mark + optional animated wordmark. */
export function Logo({ size = "md", wordmark = false, interactive = false }: Props) {
  const px = typeof size === "number" ? size : PX[size];
  const gid = useId().replace(/:/g, "");
  const [burst, setBurst] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  const surprise = () => {
    if (!interactive || burst) return;
    setBurst(true);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setBurst(false), 900);
  };

  const mark = (
    <svg
      className={"logo-mark" + (burst ? " logo-burst" : "")}
      width={px}
      height={px}
      viewBox="0 0 64 64"
      aria-hidden={interactive || wordmark ? true : undefined}
    >
      <defs>
        <linearGradient id={`ll-book-${gid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="var(--g1)" />
          <stop offset="55%" stopColor="var(--g2)" />
          <stop offset="100%" stopColor="var(--g3)" />
        </linearGradient>
      </defs>
      <rect className="logo-book" x="8" y="14" width="48" height="36" rx="8" fill={`url(#ll-book-${gid})`} />
      <path d="M32 14v36" stroke="rgba(255,255,255,0.55)" strokeWidth="2" />
      <circle className="logo-eye logo-eye-l" cx="22" cy="30" r="2.4" fill="#fff" />
      <circle className="logo-eye logo-eye-r" cx="42" cy="30" r="2.4" fill="#fff" />
      <path d="M24 38c2.5 3.5 13.5 3.5 16 0" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
      <g className={"logo-sprout" + (burst ? " grow" : "")}>
        <path d="M32 14c0-6 4-10 8-10-2 4-2 8-2 10" fill="var(--good)" />
        <path d="M32 14c0-5-4-9-8-9 2 4 2 7 2 9" fill="var(--accent)" />
      </g>
      <g className={"logo-sparkles" + (burst ? " pop" : "")} fill="var(--accent-2)">
        <path d="M12 10l1.2 2.8L16 14l-2.8 1.2L12 18l-1.2-2.8L8 14l2.8-1.2z" />
        <path d="M52 8l1 2.2L55.2 11 53 12.2 52 14.4l-1-2.2L48.8 11 51 9.8z" />
        <path d="M50 48l1.1 2.5L53.6 52 51.1 53.1 50 55.6l-1.1-2.5L46.4 52 48.9 50.9z" />
      </g>
    </svg>
  );

  const letters = "Little Learners".split("").map((ch, i) => (
    <span key={i} className="logo-letter" style={{ ["--i" as string]: i }} aria-hidden="true">
      {ch === " " ? "\u00a0" : ch}
    </span>
  ));

  const inner = (
    <>
      {mark}
      {wordmark ? (
        <span className="logo-word" aria-hidden="true">
          {letters}
        </span>
      ) : null}
    </>
  );

  if (interactive) {
    return (
      <button
        type="button"
        className={"logo logo-interactive size-" + (typeof size === "number" ? "custom" : size)}
        aria-label="Little Learners logo, tap for a surprise"
        onClick={surprise}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            surprise();
          }
        }}
      >
        {inner}
      </button>
    );
  }

  return (
    <span
      className={"logo size-" + (typeof size === "number" ? "custom" : size)}
      role="img"
      aria-label="Little Learners"
    >
      {inner}
    </span>
  );
}
