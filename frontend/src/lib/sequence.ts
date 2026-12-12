/** Fisher-Yates copy of 0..n-1. */
function fisherYates(n: number): number[] {
  const a = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/**
 * Permutation of 0..n-1 for a pool shuffle.
 * When possible, the shuffled label order differs from the original; otherwise rotates by one.
 */
export function shuffleDifferent(labels: string[]): number[] {
  const n = labels.length;
  if (n === 0) return [];
  if (n === 1) return [0];

  const allIdentical = labels.every((l) => l === labels[0]);
  let perm = fisherYates(n);
  if (allIdentical) return perm;

  const sameAsOriginal = (p: number[]) => p.every((idx, i) => labels[idx] === labels[i]);
  for (let t = 0; t < 20 && sameAsOriginal(perm); t++) {
    perm = fisherYates(n);
  }
  if (sameAsOriginal(perm)) {
    perm = [...Array.from({ length: n }, (_, i) => (i + 1) % n)];
  }
  return perm;
}

/**
 * For each slot, true when a tile is placed and its label matches the correct label for that slot.
 * Compares by text, not by data index.
 */
export function checkOrder(placed: (number | null)[], labels: string[]): boolean[] {
  return placed.map((p, slot) => p !== null && labels[p] === labels[slot]);
}
