type Mood = "idle" | "happy" | "oops" | "cheer";
type Size = "sm" | "md";

/** Decorative owl badge; mood only changes the CSS animation. */
export function Mascot({ mood, size = "md" }: { mood: Mood; size?: Size }) {
  return (
    <span className={`mascot mascot-${size} mascot-${mood}`} aria-hidden="true">🦉</span>
  );
}
