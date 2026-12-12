import { SAMPLES } from "./samples";
import { BLOCK_TYPES, type Lesson, type Refusal, type Subject } from "./types";

const API = import.meta.env.VITE_API_URL as string | undefined;
const TIMEOUT_MS = 120_000;

function abortError(): Error {
  const e = new Error("Aborted");
  e.name = "AbortError";
  return e;
}

/** Sleep that rejects with AbortError if the signal aborts. */
function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(abortError());
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(abortError());
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

/**
 * Contract: POST {API}/api/lesson {topic, subject} returns a Lesson JSON, or
 * {refused: true, message, suggestions?} when the safety filter blocks the request.
 */
export async function fetchLesson(
  topic: string,
  subject: Subject | null,
  signal?: AbortSignal,
): Promise<Lesson | Refusal> {
  if (!API) return mock(topic, subject, signal);
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  const onOuterAbort = () => ctrl.abort();
  if (signal) {
    if (signal.aborted) {
      clearTimeout(timer);
      throw abortError();
    }
    signal.addEventListener("abort", onOuterAbort);
  }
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
    if (
      (e instanceof DOMException && e.name === "AbortError") ||
      (e instanceof Error && e.name === "AbortError")
    ) {
      if (signal?.aborted) throw abortError();
      throw new Error("The lesson took too long. Please try again.");
    }
    throw e;
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onOuterAbort);
  }
}

/** Passes refusals through and drops blocks of unknown type, so one bad block never breaks a lesson. */
function clean(d: any): Lesson | Refusal {
  if (d?.refused) return { refused: true, message: String(d.message ?? "I can’t help with that one."), suggestions: d.suggestions };
  const blocks = Array.isArray(d?.blocks) ? d.blocks.filter((b: any) => BLOCK_TYPES.includes(b?.type)) : [];
  if (!blocks.length) throw new Error("The lesson came back empty. Please try again.");
  return { ...d, blocks };
}

function pickMockLesson(topic: string, subject: Subject | null): Lesson | Refusal {
  const t = topic.toLowerCase();
  if (/\b(kill|gun|weapon|bomb|sex)\b/.test(t)) return { refused: true, message: "That topic isn’t right for kids. Let’s learn something fun instead!" };
  const byWord = SAMPLES.find((l) => l.title.toLowerCase().split(" ").some((w) => w.length > 3 && t.includes(w)));
  return byWord ?? SAMPLES.find((l) => l.subject === subject) ?? SAMPLES[0];
}

async function mock(topic: string, subject: Subject | null, signal?: AbortSignal): Promise<Lesson | Refusal> {
  if (import.meta.env.DEV) {
    if (topic.startsWith("__slow")) {
      await sleep(25_000, signal);
      return pickMockLesson(topic.slice("__slow".length).trim(), subject);
    }
    if (topic.startsWith("__fail")) {
      await sleep(2_000, signal);
      throw new Error("Test failure");
    }
    if (topic.startsWith("__v2")) {
      await sleep(600, signal);
      const { GALLERY } = await import("./gallery/fixtures");
      const ids = [
        "truefalse-normal",
        "tap-normal",
        "scenario-normal",
        "mistake-normal",
        "order-normal",
        "sentence-normal",
        "groups-normal",
        "match-normal",
        "counting-normal",
        "numberline-normal",
        "quiz-normal",
        "explainer-normal",
      ];
      const blocks = [];
      for (const id of ids) {
        const fix = GALLERY.find((g) => g.id === id);
        if (!fix) {
          console.warn("DEV __v2: missing fixture", id);
          continue;
        }
        blocks.push(fix.block);
      }
      // Cast: fixtures are BlockV2; player accepts them via BlockView / DEV registry.
      return { title: "All new blocks (dev)", subject: "Math", emoji: "🧪", blocks } as Lesson;
    }
    if (topic.startsWith("__crash")) {
      await sleep(600, signal);
      const { GALLERY } = await import("./gallery/fixtures");
      const story = SAMPLES[0].blocks.find((b) => b.type === "story") ?? SAMPLES[0].blocks[0];
      const quizFix = GALLERY.find((g) => g.id === "quiz-normal");
      // Cast: intentional bad options / unknown type for BlockGuard testing (bypasses clean()).
      const brokenQuiz = {
        type: "quiz",
        question: "This quiz is broken on purpose.",
        options: null,
        answer: 0,
        explanation: "Should never render.",
      } as unknown as Lesson["blocks"][number];
      const boom = { type: "__boom" } as unknown as Lesson["blocks"][number];
      const blocks: Lesson["blocks"] = [story, brokenQuiz, boom];
      if (quizFix) blocks.push(quizFix.block as Lesson["blocks"][number]);
      else console.warn("DEV __crash: missing quiz-normal fixture");
      return { title: "Crash test (dev)", subject: "Math", emoji: "💥", blocks };
    }
  }
  await sleep(1200, signal);
  return pickMockLesson(topic, subject);
}
