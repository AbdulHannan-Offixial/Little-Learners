/** Lesson JSON contract shared with the backend (mirror this in Pydantic). */
export type Subject = "English" | "Math" | "Geography" | "Science" | "Computer";

export type Block =
  | { type: "story"; emoji: string; text: string; audio?: string }
  | { type: "explainer"; title: string; steps: { emoji: string; text: string }[] }
  | { type: "counting"; emoji: string; count: number; prompt: string }
  | { type: "quiz"; question: string; options: string[]; answer: number; explanation: string }
  | { type: "numberline"; prompt: string; min: number; max: number; start: number; target: number }
  | { type: "flashcard"; cards: { emoji?: string; front: string; back: string }[] }
  | { type: "diagram"; prompt: string; emoji: string; image?: string; labels: { x: number; y: number; name: string; info: string }[] }
  | { type: "match"; prompt: string; pairs: { left: string; right: string }[] };

/** Returned instead of a Lesson when the safety filter blocks a request. */
export interface Refusal { refused: true; message: string; suggestions?: string[] }

export const BLOCK_TYPES: string[] = ["story", "explainer", "counting", "numberline", "flashcard", "diagram", "quiz", "match"];

export interface Lesson {
  title: string;
  subject: Subject;
  emoji: string;
  blocks: Block[];
}
