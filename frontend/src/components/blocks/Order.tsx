import type { OrderBlock } from "../../typesV2";
import { SequenceBuilder } from "./SequenceBuilder";

const CHEERS = ["You put them in order!", "Perfect order!", "Nice sequencing!", "Well done!"];

/** Put steps in order (tap-to-place); does not read the steps aloud. */
export function Order({ block, onDone }: { block: OrderBlock; onDone: (ok?: boolean) => void }) {
  const items = (block.steps ?? []).map((s) => ({ label: s.text, emoji: s.emoji }));
  return (
    <SequenceBuilder
      prompt={block.prompt}
      listenText={block.prompt}
      hint={block.hint}
      items={items}
      layout="list"
      checkLabel="Check my order"
      cheers={CHEERS}
      onDone={onDone}
    />
  );
}
