/** Block types that can be wrong on the first try and count toward the score.
 *  Add new interactive block types here when they are built. */
// truefalse / tap / scenario / mistake / order / sentence / groups / sort only count once those types are enabled in BLOCK_TYPES on sync day.
export const GRADED_TYPES: ReadonlySet<string> = new Set(["quiz", "match", "numberline", "truefalse", "tap", "scenario", "mistake", "order", "sentence", "groups", "sort"]);

export function isGraded(type: string): boolean {
  return GRADED_TYPES.has(type);
}

export function countGraded(blocks: { type: string }[]): number {
  return blocks.filter((b) => isGraded(b.type)).length;
}

/** Title, message, and star count for the lesson done screen. */
export function getResult(score: number, graded: number): { stars: 1 | 2 | 3; title: string; message: string } {
  if (graded === 0) {
    return { stars: 3, title: "Lesson complete!", message: "You finished the whole lesson." };
  }
  if (score === graded) {
    return { stars: 3, title: "Perfect!", message: "Every answer was right on the first try." };
  }
  if (score / graded >= 0.5) {
    return { stars: 2, title: "Great job!", message: "Most of your answers were right on the first try." };
  }
  return { stars: 1, title: "Good try!", message: "Mistakes help your brain grow. Try the lesson again!" };
}
