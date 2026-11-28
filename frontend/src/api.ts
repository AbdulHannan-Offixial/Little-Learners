import { SAMPLES } from "./samples";
import { BLOCK_TYPES, type Lesson, type Refusal, type Subject } from "./types";

const API = import.meta.env.VITE_API_URL as string | undefined;
const TIMEOUT_MS = 120_000;

/**
 * Contract: POST {API}/api/lesson {topic, subject} returns a Lesson JSON, or
 * {refused: true, message, suggestions?} when the safety filter blocks the request.
 */
export async function fetchLesson(topic: string, subject: Subject | null): Promise<Lesson | Refusal> {
  if (!API) return mock(topic, subject);
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const r = await fetch(`${API}/api/lesson`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, subject }),
      signal: ctrl.signal,
    });
    if (!r.ok) throw new Error(`The server returned an error (${r.status}).`);
    return clean(await r.json());
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw new Error("The lesson took too long. Please try again.");
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

/** Passes refusals through and drops blocks of unknown type, so one bad block never breaks a lesson. */
function clean(d: any): Lesson | Refusal {
  if (d?.refused) return { refused: true, message: String(d.message ?? "I can’t help with that one."), suggestions: d.suggestions };
  const blocks = Array.isArray(d?.blocks) ? d.blocks.filter((b: any) => BLOCK_TYPES.includes(b?.type)) : [];
  if (!blocks.length) throw new Error("The lesson came back empty. Please try again.");
  return { ...d, blocks };
}

async function mock(topic: string, subject: Subject | null): Promise<Lesson | Refusal> {
  await new Promise((res) => setTimeout(res, 1200));
  const t = topic.toLowerCase();
  if (/\b(kill|gun|weapon|bomb|sex)\b/.test(t)) return { refused: true, message: "That topic isn’t right for kids. Let’s learn something fun instead!" };
  const byWord = SAMPLES.find((l) => l.title.toLowerCase().split(" ").some((w) => w.length > 3 && t.includes(w)));
  return byWord ?? SAMPLES.find((l) => l.subject === subject) ?? SAMPLES[0];
}
