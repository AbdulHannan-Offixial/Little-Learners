import { lazy, Suspense, useEffect, useState } from "react";
import { motion } from "motion/react";
import type { Block } from "../types";
import type { QuizBlockV2 } from "../typesV2";
import { Counting } from "./blocks/Counting";
import { Match } from "./blocks/Match";
import { NumberLine } from "./blocks/NumberLine";
import { BlockFrame } from "./shell/BlockFrame";
import { Listen } from "./shell/Listen";
import { useBlockState } from "./shell/useBlockState";

/** DEV-only lazy bridge to v2 registry; eliminated from production builds. */
const DevV2Block = import.meta.env.DEV
  ? lazy(() => import("./blocks-dev/DevV2Block"))
  : null;

type Done = (ok?: boolean) => void;
type Of<T extends Block["type"]> = Extract<Block, { type: T }>;

const QUIZ_CHEERS = ["Yes! That's right!", "Nice one!", "You got it!", "Brilliant!"];

function Story({ b, onDone }: { b: Of<"story">; onDone: Done }) {
  useEffect(() => onDone(), []);
  return (
    <div className="card center">
      <motion.div className="hero-emoji" animate={{ y: [0, -14, 0] }} transition={{ repeat: Infinity, duration: 1.6 }}>{b.emoji}</motion.div>
      <p className="story">{b.text}</p>
      <Listen text={b.text} audio={b.audio} />
    </div>
  );
}

function Explainer({ b, onDone }: { b: Of<"explainer">; onDone: Done }) {
  const [n, setN] = useState(1);
  useEffect(() => { if (n === b.steps.length) onDone(); }, [n]);
  return (
    <div className="card">
      <h2>{b.title}</h2>
      {b.steps.slice(0, n).map((s, i) => (
        <motion.div key={i} className="step" initial={{ opacity: 0, x: -30 }} animate={{ opacity: 1, x: 0 }}>
          <span className="step-emoji">{s.emoji}</span><span>{s.text}</span>
          <Listen text={s.text} />
        </motion.div>
      ))}
      {n < b.steps.length && <button className="btn alt" onClick={() => setN(n + 1)}>Show next step</button>}
    </div>
  );
}

function Quiz({ b, onDone }: { b: QuizBlockV2; onDone: Done }) {
  const { status, attempts, wrong, correct } = useBlockState(onDone);
  const [wrongOpts, setWrongOpts] = useState<number[]>([]);
  const pick = (i: number) => {
    if (status === "correct" || wrongOpts.includes(i)) return;
    if (i === b.answer) correct();
    else { setWrongOpts((w) => [...w, i]); wrong(); }
  };
  const feedback =
    status === "correct"
      ? { kind: "correct" as const, message: QUIZ_CHEERS[Math.min(Math.max(attempts - 1, 0), QUIZ_CHEERS.length - 1)], explanation: b.explanation }
      : status === "wrong"
        ? { kind: "wrong" as const, message: "Not quite. Try another one!" }
        : null;
  return (
    <BlockFrame prompt={b.question} listenText={b.question} hint={b.hint} feedback={feedback}>
      <div className="opts">
        {b.options.map((o, i) => (
          <motion.button key={i} type="button" whileTap={{ scale: 0.95 }} animate={wrongOpts.includes(i) ? { x: [0, -8, 8, -8, 0] } : {}}
            className={"opt" + (status === "correct" && i === b.answer ? " good" : "") + (wrongOpts.includes(i) ? " bad" : "")}
            disabled={status === "correct" || wrongOpts.includes(i)}
            onClick={() => pick(i)}>{o}</motion.button>
        ))}
      </div>
    </BlockFrame>
  );
}

function Flashcard({ b, onDone }: { b: Of<"flashcard">; onDone: Done }) {
  const [k, setK] = useState(0);
  const [flip, setFlip] = useState(false);
  const [seen, setSeen] = useState<number[]>([]);
  const c = b.cards[k];
  const turn = () => {
    setFlip(!flip);
    if (!flip && !seen.includes(k)) {
      const s = [...seen, k];
      setSeen(s);
      if (s.length === b.cards.length) onDone();
    }
  };
  const go = (d: number) => { setK(k + d); setFlip(false); };
  return (
    <div className="card center">
      <h2>Tap the card to flip it</h2>
      <motion.button className="flip" animate={{ rotateY: flip ? 180 : 0 }} transition={{ duration: 0.5 }} onClick={turn}>
        <span style={{ transform: flip ? "rotateY(180deg)" : "none" }}>{flip ? c.back : <>{c.emoji}<br />{c.front}</>}</span>
      </motion.button>
      <Listen text={flip ? c.back : c.front} />
      <div className="row">
        <button className="btn alt" disabled={k === 0} onClick={() => go(-1)}>Back</button>
        <button className="btn alt" disabled={k === b.cards.length - 1} onClick={() => go(1)}>Next card</button>
      </div>
    </div>
  );
}

function Diagram({ b, onDone }: { b: Of<"diagram">; onDone: Done }) {
  const [seen, setSeen] = useState<number[]>([]);
  const [open, setOpen] = useState<number | null>(null);
  const tap = (i: number) => {
    setOpen(i);
    if (!seen.includes(i)) {
      const s = [...seen, i];
      setSeen(s);
      if (s.length === b.labels.length) onDone();
    }
  };
  const cur = open === null ? null : b.labels[open];
  return (
    <div className="card center">
      <h2>{b.prompt}</h2>
      <div className="diagram">
        {b.image ? <img src={b.image} alt="" /> : <span className="bigpic">{b.emoji}</span>}
        {b.labels.map((l, i) => (
          <motion.button key={i} className={"hot" + (seen.includes(i) ? " seen" : "")} style={{ left: `${l.x}%`, top: `${l.y}%` }}
            whileTap={{ scale: 0.85 }} onClick={() => tap(i)} aria-label={l.name}>{i + 1}</motion.button>
        ))}
      </div>
      <p className="story">{cur ? <><b>{cur.name}:</b> {cur.info}</> : "Tap a number to learn more."}</p>
      {cur && <Listen text={`${cur.name}. ${cur.info}`} />}
    </div>
  );
}

export function BlockView({ block, onDone }: { block: Block; onDone: Done }) {
  switch (block.type) {
    case "story": return <Story b={block} onDone={onDone} />;
    case "explainer": return <Explainer b={block} onDone={onDone} />;
    case "counting": return <Counting block={block} onDone={onDone} />;
    case "quiz": return <Quiz b={block} onDone={onDone} />;
    case "numberline": return <NumberLine block={block} onDone={onDone} />;
    case "flashcard": return <Flashcard b={block} onDone={onDone} />;
    case "diagram": return <Diagram b={block} onDone={onDone} />;
    case "match": return <Match block={block} onDone={onDone} />;
    default: {
      const type = (block as { type: string }).type;
      if (import.meta.env.DEV && DevV2Block) {
        return (
          <Suspense fallback={<p className="note">Loading...</p>}>
            <DevV2Block block={block as { type: string }} onDone={onDone} />
          </Suspense>
        );
      }
      throw new Error("Unsupported block type: " + type);
    }
  }
}
