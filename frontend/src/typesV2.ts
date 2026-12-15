/**
 * DRAFT of lesson format v2. Not used by the app. At sync day with the backend,
 * these definitions move into types.ts and BLOCK_TYPES in api.ts is extended.
 * Anything marked ASSUMPTION must be confirmed with Hannan.
 */
import type { Block } from "./types";

export interface TrueFalseBlock {
  type: "truefalse";
  hint?: string;
  /** 1–5 statements */
  statements: { text: string; answer: boolean; explanation: string }[];
}

export interface SortBlock {
  type: "sort";
  hint?: string;
  prompt: string;
  /** 2–3 buckets */
  buckets: { name: string; emoji: string }[];
  /** 3–8 items; bucket is an index into buckets */
  items: { text: string; emoji?: string; bucket: number }[];
}

export interface OrderBlock {
  type: "order";
  hint?: string;
  prompt: string;
  /** 3–6 steps in the CORRECT order; the app shuffles for play */
  steps: { text: string; emoji?: string }[];
}

export interface TapBlock {
  type: "tap";
  hint?: string;
  prompt: string;
  /** 3–8 items; exactly ONE item has correct: true */
  items: { emoji: string; label: string; correct: boolean }[];
}

export interface SentenceBlock {
  type: "sentence";
  hint?: string;
  prompt: string;
  /** 3–10 words in the correct order; the app shuffles for play */
  words: string[];
}

export interface MistakeBlock {
  type: "mistake";
  hint?: string;
  prompt: string;
  /** 3–6 lines */
  items: string[];
  wrong: number;
  fix: string;
  explanation: string;
}

export interface GroupsBlock {
  type: "groups";
  hint?: string;
  emoji: string;
  /** max 5 */
  groups: number;
  /** max 6 */
  per_group: number;
  prompt: string;
  /**
   * ASSUMPTION: exactly 3 distinct numbers, one of them equals groups * per_group,
   * sent by the backend in random order.
   */
  choices: number[];
}

export interface ScenarioBlock {
  type: "scenario";
  hint?: string;
  situation: string;
  emoji: string;
  /** 2–3 choices */
  choices: { text: string; good: boolean; feedback: string }[];
}

export interface MemoryBlock {
  type: "memory";
  hint?: string;
  /** ASSUMPTION: prompt is optional */
  prompt?: string;
  /** 3–6 pairs */
  pairs: { a: string; b: string }[];
}

/** Same as current Match, plus optional emoji on each pair. */
export interface MatchBlockV2 {
  type: "match";
  hint?: string;
  prompt: string;
  pairs: { left: string; right: string; emoji?: string }[];
}

/**
 * Same as current Explainer, plus optional animation.
 * ASSUMPTION: animation is a name from a fixed list; unknown names fall back to "fade_in".
 */
export interface ExplainerBlockV2 {
  type: "explainer";
  hint?: string;
  title: string;
  animation?: string;
  steps: { emoji: string; text: string }[];
}

/** hint is optional on quiz, counting and numberline (confirmed by Hannan); the schema and types.ts change on sync day. */
export type QuizBlockV2 = Extract<Block, { type: "quiz" }> & { hint?: string };
export type CountingBlockV2 = Extract<Block, { type: "counting" }> & { hint?: string };
export type NumberLineBlockV2 = Extract<Block, { type: "numberline" }> & { hint?: string };

export type BlockV2 =
  | Block
  | TrueFalseBlock
  | SortBlock
  | OrderBlock
  | TapBlock
  | SentenceBlock
  | MistakeBlock
  | GroupsBlock
  | ScenarioBlock
  | MemoryBlock
  | MatchBlockV2
  | ExplainerBlockV2
  | QuizBlockV2
  | CountingBlockV2
  | NumberLineBlockV2;

/** The 9 brand-new block type names (not counting Match/Explainer upgrades). */
export const V2_NEW_TYPES: readonly string[] = [
  "truefalse",
  "sort",
  "order",
  "tap",
  "sentence",
  "mistake",
  "groups",
  "scenario",
  "memory",
];

/*
 * Limits (min–max) for easy compare with the backend schema:
 * | type       | field       | min | max |
 * | truefalse  | statements  | 1   | 5   |
 * | sort       | buckets     | 2   | 3   |
 * | sort       | items       | 3   | 8   |
 * | order      | steps       | 3   | 6   |
 * | tap        | items       | 3   | 8   |
 * | sentence   | words       | 3   | 10  |
 * | mistake    | items       | 3   | 6   |
 * | groups     | groups      | 1   | 5   |
 * | groups     | per_group   | 1   | 6   |
 * | groups     | choices     | 3   | 3   |  (ASSUMPTION: exactly 3)
 * | scenario   | choices     | 2   | 3   |
 * | memory     | pairs       | 3   | 6   |
 */

/*
 * ASSUMPTIONS TO CONFIRM WITH HANNAN
 * ~~1. GroupsBlock.choices…~~ → confirmed 7 Dec (see below)
 * ~~2. MemoryBlock.prompt optional…~~ → confirmed 7 Dec
 * ~~3. Explainer animation allow-list / fade_in…~~ → confirmed 7 Dec (backend rejects unknown)
 * ~~4. Optional hint on new v2 blocks…~~ → confirmed 7 Dec (also quiz/match/numberline/counting)
 * 5. MatchBlockV2 pairs may include optional emoji?: string without breaking v1 Match consumers. (OPEN)
 * ~~6. Groups min 1 / max 5 boxes and 6 emojis…~~ → confirmed 7 Dec
 * ~~7. Sort bucket 0-based…~~ → confirmed 7 Dec
 * ~~8. Order/sentence stored correct, player shuffles…~~ → confirmed 7 Dec (+ always a different shuffle; player guard)
 * ~~9. MistakeBlock.wrong 0-based…~~ → confirmed 7 Dec
 * 10. Subject enum values vs display labels until sync day. (partially confirmed 7 Dec — see below)
 * 11. ScenarioBlock: at least one choice has good: true; the player accepts any good choice and shows a "not ready" card if none is good. (OPEN)
 * 12. MistakeBlock: lines and fix are assumed to be 1-120 characters, explanation 1-600; the player does not shuffle the lines. (OPEN)
 * 13. MatchBlockV2: pair emoji is shown on the left tile only (and on the right tile after the pair is matched) so it does not give away the answer. Please confirm this is the meaning of the emoji field. (OPEN)
 * 14. OrderBlock: steps must have different texts (the check compares text, not index), and the player does tap-to-place, not drag. (OPEN)
 * 15. SentenceBlock: the player shows words exactly as stored; the sentence read aloud after success is words.join(' '); words with the same text are interchangeable in the check. (OPEN)
 * 16. GroupsBlock: the player keeps choices in the order sent; filling the boxes can never be wrong (only the choice counts for the score); a full 5 x 6 block needs 30 taps, so smaller numbers are recommended for most lessons. (OPEN)
 * 17. NumberLine: a wrong tap shows 'Try a bigger number' or 'Try a smaller number' (derived from target); counting stays ungraded. (OPEN)
 * 18. MemoryBlock: not scored (flipping a wrong card is part of the game); two cards match when they belong to the same pair or have identical text ignoring case; pair texts are 1-120 characters. (OPEN)
 * 19. SortBlock: the player uses tap-to-place instead of dragging (tap an item, then tap its group); every bucket should receive at least one item; item texts are 1-120 characters, bucket names up to about 30. (OPEN)
 * 20. Explainer animation: the player builds fade_in, count_up, number_line_hop and flow_arrows; the other five allow-list names (highlight_words, group_merge, split_parts, cycle_loop, timeline) currently fall back to fade_in. Animations are driven only by the title and steps (emoji + text), no extra fields. (OPEN)
 * 21. Explainer steps: 1-8 steps, texts 1-600 characters, emoji 1-16 characters. (OPEN)
 */

/*
 * CONFIRMED BY HANNAN (7 Dec)
 * - groups choices: exactly 3 distinct numbers including groups*per_group, random order; min 1 / max 5 boxes and 6 emojis per box.
 * - memory prompt optional; player default text "Find the pairs".
 * - tap: exactly one item has correct: true.
 * - sentence words stored as displayed (capitals + punctuation attached); only the uniqueness/repeat check ignores case/punctuation.
 * - hint optional on every interactive block including quiz, match, numberline, counting.
 * - sort bucket and mistake wrong are 0-based indices.
 * - order/sentence: always a different shuffle available; keep a player-side guard.
 * - subject value stays "Computer" (label only); "Science" becomes "Social Science" on sync day only.
 * - explainer animation = fixed allow-list of 9 names (fade_in default, count_up, number_line_hop, flow_arrows, highlight_words, group_merge, split_parts, cycle_loop, timeline); backend rejects unknown.
 */
