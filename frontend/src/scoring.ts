/** Block types that can be wrong on the first try and count toward the score.
 *  Add new interactive block types here when they are built. */
export const GRADED_TYPES: ReadonlySet<string> = new Set(["quiz", "match", "numberline"]);

export function isGraded(type: string): boolean {
  return GRADED_TYPES.has(type);
}

export function countGraded(blocks: { type: string }[]): number {
  return blocks.filter((b) => isGraded(b.type)).length;
}
