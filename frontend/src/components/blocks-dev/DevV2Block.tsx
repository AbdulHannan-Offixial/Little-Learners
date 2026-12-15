import { BLOCKS_V2 } from "../blocks/registry";

/** DEV-only: render a registered v2 block inside the real player. */
export default function DevV2Block({
  block,
  onDone,
}: {
  block: { type: string };
  onDone: (ok?: boolean) => void;
}) {
  const Comp = BLOCKS_V2[block.type];
  if (!Comp) throw new Error("Unsupported block type: " + block.type);
  return <Comp block={block} onDone={onDone} />;
}
