/** Fixed allow-list agreed with Hannan; fade_in is the default. */
export const ANIMATION_NAMES = [
  "fade_in",
  "count_up",
  "number_line_hop",
  "flow_arrows",
  "highlight_words",
  "group_merge",
  "split_parts",
  "cycle_loop",
  "timeline",
] as const;

export type AnimationName = (typeof ANIMATION_NAMES)[number];

/** Animations the player can actually render today; extend when more animations are built. */
export const BUILT_ANIMATIONS = new Set(["fade_in", "count_up", "number_line_hop", "flow_arrows"]);

export type BuiltAnimation = "fade_in" | "count_up" | "number_line_hop" | "flow_arrows";

/**
 * Returns a built animation name. Missing, unknown, or not-yet-built names become fade_in.
 * Never throws.
 */
export function resolveAnimation(name?: string): BuiltAnimation {
  if (name && BUILT_ANIMATIONS.has(name)) return name as BuiltAnimation;
  return "fade_in";
}
