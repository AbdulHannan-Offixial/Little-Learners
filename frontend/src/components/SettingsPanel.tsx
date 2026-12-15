import { useEffect, useId, useRef, useState } from "react";
import {
  THEMES,
  getAnimations,
  getTextSize,
  getTheme,
  setAnimations,
  setTextSize,
  setTheme,
  type ThemeId,
} from "../lib/theme";

/** Palette button + popover for theme, animations, and text size. */
export function SettingsPanel() {
  const [open, setOpen] = useState(false);
  const [theme, setThemeState] = useState<ThemeId>(() => getTheme());
  const [anim, setAnimState] = useState<"on" | "off">(() => getAnimations());
  const [text, setTextState] = useState<"normal" | "large">(() => getTextSize());
  const btnRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        btnRef.current?.focus();
      }
    };
    const onPtr = (e: MouseEvent | TouchEvent) => {
      const t = e.target as Node;
      if (panelRef.current?.contains(t) || btnRef.current?.contains(t)) return;
      setOpen(false);
      btnRef.current?.focus();
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onPtr);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onPtr);
    };
  }, [open]);

  const pickTheme = (id: ThemeId) => {
    setTheme(id);
    setThemeState(id);
  };
  const toggleAnim = () => {
    const next = anim === "on" ? "off" : "on";
    setAnimations(next);
    setAnimState(next);
  };
  const toggleText = () => {
    const next = text === "normal" ? "large" : "normal";
    setTextSize(next);
    setTextState(next);
  };

  return (
    <div className="settings">
      <button
        ref={btnRef}
        type="button"
        className="settings-btn"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? titleId : undefined}
        aria-label="Open appearance settings"
        onClick={() => setOpen((o) => !o)}
      >
        <span aria-hidden="true">🎨</span>
      </button>
      {open ? (
        <div
          ref={panelRef}
          className="settings-panel"
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
        >
          <h2 id={titleId} className="settings-title">
            Look & feel
          </h2>
          <p className="settings-label" id={`${titleId}-themes`}>
            Theme
          </p>
          <div className="settings-swatches" role="radiogroup" aria-labelledby={`${titleId}-themes`}>
            {THEMES.map((t) => (
              <button
                key={t.id}
                type="button"
                role="radio"
                aria-checked={theme === t.id}
                className={"settings-swatch" + (theme === t.id ? " on" : "")}
                onClick={() => pickTheme(t.id)}
              >
                <span
                  className="settings-swatch-colors"
                  aria-hidden="true"
                  style={{
                    background: `linear-gradient(135deg, ${t.swatches[0]}, ${t.swatches[1]} 55%, ${t.swatches[2]})`,
                  }}
                />
                <span className="settings-swatch-emoji" aria-hidden="true">
                  {t.emoji}
                </span>
                <span className="settings-swatch-label">{t.label}</span>
              </button>
            ))}
          </div>
          <div className="settings-row">
            <span id={`${titleId}-anim`}>Animations</span>
            <button
              type="button"
              role="switch"
              aria-checked={anim === "on"}
              aria-labelledby={`${titleId}-anim`}
              className={"settings-switch" + (anim === "on" ? " on" : "")}
              onClick={toggleAnim}
            >
              <span className="settings-switch-knob" aria-hidden="true" />
              <span className="settings-sr">{anim === "on" ? "On" : "Off"}</span>
            </button>
          </div>
          <div className="settings-row">
            <span id={`${titleId}-text`}>Text size</span>
            <button
              type="button"
              className="settings-text-btn"
              aria-labelledby={`${titleId}-text`}
              aria-pressed={text === "large"}
              onClick={toggleText}
            >
              {text === "large" ? "Large" : "Normal"}
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
