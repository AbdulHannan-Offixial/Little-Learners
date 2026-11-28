import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import type { Block } from "../types";

type Done = (correct?: boolean) => void;
type Of<T extends Block["type"]> = Extract<Block, { type: T }>;

/** Browser text-to-speech placeholder; replace with Kokoro audio from the backend later. */
function speak(text: string) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "en-US";
  u.rate = 0.9;
  speechSynthesis.speak(u);
}

const Listen = ({ text, audio }: { text: string; audio?: string }) => (
  <button className="listen" onClick={() => (audio ? new Audio(audio).play() : speak(text))}>🔊 Listen</button>
);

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

function Counting({ b, onDone }: { b: Of<"counting">; onDone: Done }) {
  const [tapped, setTapped] = useState<number[]>([]);
  const tap = (i: number) => {
    if (tapped.includes(i)) return;
    const next = [...tapped, i];
    setTapped(next);
    if (next.length === b.count) onDone(true);
  };
  return (
    <div className="card center">
      <h2>{b.prompt}</h2>
      <div className="row">
        {Array.from({ length: b.count }, (_, i) => (
          <motion.button key={i} className={"item" + (tapped.includes(i) ? " on" : "")} whileTap={{ scale: 0.8 }} onClick={() => tap(i)}>
            {b.emoji}{tapped.includes(i) && <span className="num">{tapped.indexOf(i) + 1}</span>}
          </motion.button>
        ))}
      </div>
      <p className="big">{tapped.length === b.count ? `You counted ${b.count}! 🎉` : tapped.length}</p>
    </div>
  );
}

function Quiz({ b, onDone }: { b: Of<"quiz">; onDone: Done }) {
  const [wrong, setWrong] = useState<number[]>([]);
  const [right, setRight] = useState(false);
  const pick = (i: number) => {
    if (right) return;
    if (i === b.answer) { setRight(true); onDone(wrong.length === 0); }
    else if (!wrong.includes(i)) setWrong([...wrong, i]);
  };
  return (
    <div className="card">
      <h2>{b.question}</h2>
      <Listen text={b.question} />
      <div className="opts">
        {b.options.map((o, i) => (
          <motion.button key={i} whileTap={{ scale: 0.95 }} animate={wrong.includes(i) ? { x: [0, -8, 8, -8, 0] } : {}}
            className={"opt" + (right && i === b.answer ? " good" : "") + (wrong.includes(i) ? " bad" : "")} onClick={() => pick(i)}>{o}</motion.button>
        ))}
      </div>
      {right && <p className="note">🎉 {b.explanation}</p>}
      {!right && wrong.length > 0 && <p className="note">Not quite. Try another one!</p>}
    </div>
  );
}

function Match({ b, onDone }: { b: Of<"match">; onDone: Done }) {
  const rights = useMemo(() => b.pairs.map((p) => p.right).sort(() => Math.random() - 0.5), [b]);
  const [sel, setSel] = useState<string | null>(null);
  const [done, setDone] = useState<string[]>([]);
  const [miss, setMiss] = useState(0);
  const [flash, setFlash] = useState<string | null>(null);
  const partner = (l: string) => b.pairs.find((p) => p.left === l)!.right;
  const pickRight = (r: string) => {
    if (!sel || done.includes(r)) return;
    if (partner(sel) === r) {
      const d = [...done, r];
      setDone(d); setSel(null);
      if (d.length === b.pairs.length) onDone(miss === 0);
    } else { setMiss(miss + 1); setFlash(r); setTimeout(() => setFlash(null), 400); }
  };
  return (
    <div className="card">
      <h2>{b.prompt}</h2>
      <p className="note">Tap a word on the left, then its match on the right.</p>
      <div className="cols">
        <div className="opts">{b.pairs.map((p) => (
          <button key={p.left} className={"opt" + (sel === p.left ? " sel" : "") + (done.includes(p.right) ? " good" : "")}
            onClick={() => !done.includes(p.right) && setSel(p.left)}>{p.left}</button>))}</div>
        <div className="opts">{rights.map((r) => (
          <motion.button key={r} animate={flash === r ? { x: [0, -8, 8, -8, 0] } : {}}
            className={"opt" + (done.includes(r) ? " good" : "") + (flash === r ? " bad" : "")} onClick={() => pickRight(r)}>{r}</motion.button>))}</div>
      </div>
    </div>
  );
}

function NumberLine({ b, onDone }: { b: Of<"numberline">; onDone: Done }) {
  const [at, setAt] = useState(b.start);
  const [tries, setTries] = useState(0);
  const [ok, setOk] = useState(false);
  const nums = Array.from({ length: b.max - b.min + 1 }, (_, k) => b.min + k);
  const pick = (n: number) => {
    if (ok) return;
    setAt(n);
    if (n === b.target) { setOk(true); onDone(tries === 0); } else setTries(tries + 1);
  };
  return (
    <div className="card center">
      <h2>{b.prompt}</h2>
      <div className="nline">
        {nums.map((n) => (
          <button key={n} className={"tick" + (ok && n === b.target ? " good" : "")} onClick={() => pick(n)}>
            {n === at && <motion.span layoutId="frog" className="frog">🐸</motion.span>}{n}
          </button>
        ))}
      </div>
      {ok ? <p className="big">Yes, {b.target}! 🎉</p> : tries > 0 && <p className="note">Not quite. Try another number!</p>}
    </div>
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
    case "counting": return <Counting b={block} onDone={onDone} />;
    case "quiz": return <Quiz b={block} onDone={onDone} />;
    case "numberline": return <NumberLine b={block} onDone={onDone} />;
    case "flashcard": return <Flashcard b={block} onDone={onDone} />;
    case "diagram": return <Diagram b={block} onDone={onDone} />;
    case "match": return <Match b={block} onDone={onDone} />;
  }
}
