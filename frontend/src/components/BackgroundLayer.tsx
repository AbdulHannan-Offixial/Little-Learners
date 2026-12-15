import { useEffect, useState } from "react";
import { getTheme, type ThemeId } from "../lib/theme";

const EMOJI: Record<ThemeId, string[]> = {
  sunny: ["☀️", "☁️", "🌈", "⭐", "☀️", "☁️", "⭐", "🌈", "☁️", "⭐"],
  ocean: ["🫧", "🐠", "🐚", "🌊", "🫧", "🐠", "🌊", "🐚", "🫧", "🐠"],
  forest: ["🍃", "🌿", "🦋", "🍄", "🍃", "🌿", "🦋", "🍄", "🍃", "🌿"],
  candy: ["🍬", "⭐", "💖", "🍭", "🍬", "⭐", "💖", "🍭", "🍬", "⭐"],
  space: ["⭐", "🪐", "🚀", "🌙", "⭐", "🪐", "🚀", "🌙", "⭐", "🪐"],
  night: ["✨", "🌙", "⭐", "✨", "🌙", "⭐", "✨", "🌙", "⭐", "✨"],
};

/** Soft gradient + doodle pattern + drifting emoji; mounted once, aria-hidden. */
export function BackgroundLayer() {
  const [theme, setThemeState] = useState<ThemeId>(() => getTheme());
  const [hidden, setHidden] = useState(() => document.hidden);

  useEffect(() => {
    const onVis = () => setHidden(document.hidden);
    document.addEventListener("visibilitychange", onVis);
    const obs = new MutationObserver(() => {
      const t = document.documentElement.dataset.theme as ThemeId | undefined;
      if (t && t in EMOJI) setThemeState(t);
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => {
      document.removeEventListener("visibilitychange", onVis);
      obs.disconnect();
    };
  }, []);

  const list = EMOJI[theme] ?? EMOJI.sunny;

  return (
    <div
      className={"bg-layer" + (hidden ? " paused" : "")}
      aria-hidden="true"
    >
      <div className="bg-gradient" />
      <div className="bg-pattern" />
      <div className="bg-floaters">
        {list.map((e, i) => (
          <span
            key={theme + i}
            className="bg-floater"
            style={{
              ["--i" as string]: i,
              ["--x" as string]: `${6 + (i % 5) * 22}%`,
              ["--y" as string]: `${8 + Math.floor(i / 5) * 42 + (i % 3) * 8}%`,
              ["--dur" as string]: `${14 + (i % 5) * 2.8}s`,
              ["--delay" as string]: `${-i * 2.1}s`,
            }}
          >
            {e}
          </span>
        ))}
      </div>
    </div>
  );
}
