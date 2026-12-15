import type { SentenceBlock } from "../../typesV2";
import { SequenceBuilder } from "./SequenceBuilder";

const CHEERS = ["You built the sentence!", "Perfect sentence!", "Great reading!", "Well done!"];

/** Build a sentence from shuffled words (tap-to-place); reads the sentence only after success. */
export function Sentence({ block, onDone }: { block: SentenceBlock; onDone: (ok?: boolean) => void }) {
  const words = block.words ?? [];
  const items = words.map((label) => ({ label }));
  return (
    <SequenceBuilder
      prompt={block.prompt}
      listenText={block.prompt}
      doneListenText={words.join(" ")}
      hint={block.hint}
      items={items}
      layout="inline"
      checkLabel="Check my sentence"
      cheers={CHEERS}
      onDone={onDone}
    />
  );
}
