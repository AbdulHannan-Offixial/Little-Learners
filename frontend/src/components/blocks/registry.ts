import type { ComponentType } from "react";
import { Groups } from "./Groups";
import { Memory } from "./Memory";
import { Mistake } from "./Mistake";
import { Order } from "./Order";
import { Scenario } from "./Scenario";
import { Sentence } from "./Sentence";
import { Sort } from "./Sort";
import { Tap } from "./Tap";
import { TrueFalse } from "./TrueFalse";

/**
 * When a v2 block is built, register it here.
 * On sync day the player's BlockView falls back to this registry for types it does not know.
 */
export const BLOCKS_V2: Record<string, ComponentType<{ block: any; onDone: (ok?: boolean) => void }>> = {
  truefalse: TrueFalse,
  tap: Tap,
  scenario: Scenario,
  mistake: Mistake,
  order: Order,
  sentence: Sentence,
  groups: Groups,
  memory: Memory,
  sort: Sort,
};
