import { useEffect, useState } from "react";

type Props = { stars: number };

const COLORS = [
  "var(--g1)",
  "var(--g2)",
  "var(--g3)",
  "var(--accent)",
  "var(--accent-2)",
  "var(--good)",
];

/** One-shot confetti / sparkle burst for the done screen. */
export function Confetti({ stars }: Props) {
  const [alive, setAlive] = useState(true);

  useEffect(() => {
    if (stars < 2) {
      setAlive(false);
      return;
    }
    const ms = stars >= 3 ? 1600 : 900;
    const t = setTimeout(() => setAlive(false), ms);
    return () => clearTimeout(t);
  }, [stars]);

  if (!alive || stars < 2) return null;
  if (typeof document !== "undefined" && document.documentElement.dataset.anim === "off") return null;

  const n = stars >= 3 ? 28 : 12;
  const mode = stars >= 3 ? "fall" : "sparkle";

  return (
    <div className={"confetti confetti-" + mode} aria-hidden="true">
      {Array.from({ length: n }, (_, i) => (
        <span
          key={i}
          className="confetti-bit"
          style={{
            ["--i" as string]: i,
            ["--c" as string]: COLORS[i % COLORS.length],
            ["--x" as string]: `${(i * 37) % 100}%`,
            ["--delay" as string]: `${(i % 8) * 0.04}s`,
            ["--rot" as string]: `${(i * 47) % 360}deg`,
          }}
        />
      ))}
    </div>
  );
}
