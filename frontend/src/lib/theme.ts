import type { Subject } from "../types";

export type ThemeId = "sunny" | "ocean" | "forest" | "candy" | "space" | "night";

export const THEMES: {
  id: ThemeId;
  label: string;
  emoji: string;
  swatches: [string, string, string];
  meta: string;
}[] = [
  { id: "sunny", label: "Sunny", emoji: "☀️", swatches: ["#FFF6E0", "#FFB347", "#FF7A59"], meta: "#FFB347" },
  { id: "ocean", label: "Ocean", emoji: "🌊", swatches: ["#E6F7FF", "#3DB8E8", "#1A7FBF"], meta: "#3DB8E8" },
  { id: "forest", label: "Forest", emoji: "🌿", swatches: ["#EAF8EE", "#4CAF70", "#2E7D4F"], meta: "#4CAF70" },
  { id: "candy", label: "Candy", emoji: "🍬", swatches: ["#FFF0F6", "#FF7AB8", "#A855F7"], meta: "#FF7AB8" },
  { id: "space", label: "Space", emoji: "🚀", swatches: ["#1A1440", "#5A3FE0", "#B83D9A"], meta: "#2A1F5C" },
  { id: "night", label: "Night", emoji: "🌙", swatches: ["#0D0E11", "#2A68E8", "#6A40D0"], meta: "#111216" },
];

const THEME_IDS = new Set(THEMES.map((t) => t.id));

function safeGet(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeSet(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* ignore */
  }
}

function migrateTheme(raw: string | null): ThemeId | null {
  if (!raw) return null;
  if (raw === "light") return "sunny";
  if (raw === "dark") return "night";
  if (THEME_IDS.has(raw as ThemeId)) return raw as ThemeId;
  return null;
}

export function getTheme(): ThemeId {
  const migrated = migrateTheme(safeGet("theme"));
  if (migrated) return migrated;
  try {
    return matchMedia("(prefers-color-scheme: dark)").matches ? "night" : "sunny";
  } catch {
    return "sunny";
  }
}

export function setTheme(id: ThemeId) {
  document.documentElement.dataset.theme = id;
  safeSet("theme", id);
  const meta = document.querySelector('meta[name="theme-color"]');
  const t = THEMES.find((x) => x.id === id);
  if (meta && t) meta.setAttribute("content", t.meta);
}

export function getAnimations(): "on" | "off" {
  const saved = safeGet("anim");
  if (saved === "on" || saved === "off") return saved;
  try {
    return matchMedia("(prefers-reduced-motion: reduce)").matches ? "off" : "on";
  } catch {
    return "on";
  }
}

export function setAnimations(v: "on" | "off") {
  document.documentElement.dataset.anim = v;
  safeSet("anim", v);
}

export function getTextSize(): "normal" | "large" {
  const saved = safeGet("textSize");
  return saved === "large" ? "large" : "normal";
}

export function setTextSize(v: "normal" | "large") {
  document.documentElement.dataset.text = v;
  safeSet("textSize", v);
}

/** Apply stored theme/anim/text before first paint (app + gallery). */
export function initTheme() {
  setTheme(getTheme());
  setAnimations(getAnimations());
  setTextSize(getTextSize());
}

export function subjectAccent(subject: Subject | string | null | undefined): {
  emoji: string;
  token: string;
  label: string;
} {
  switch (subject) {
    case "English":
      return { emoji: "📚", token: "var(--s-english)", label: "English" };
    case "Math":
      return { emoji: "🔢", token: "var(--s-math)", label: "Math" };
    case "Geography":
      return { emoji: "🌍", token: "var(--s-geo)", label: "Geography" };
    case "Science":
      return { emoji: "🌱", token: "var(--s-social)", label: "Social Science" };
    case "Computer":
      return { emoji: "💻", token: "var(--s-computer)", label: "Computer" };
    default:
      return { emoji: "✨", token: "var(--accent)", label: subject ?? "Lesson" };
  }
}
