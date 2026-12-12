import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import { fetchLesson } from "./api";
import { BlockGuard } from "./components/BlockGuard";
import { BlockView } from "./components/Blocks";
import { LoadingPanel } from "./components/LoadingPanel";
import { Mascot } from "./components/shell/Mascot";
import { countGraded, getResult, isGraded } from "./scoring";
import type { Lesson, Refusal, Subject } from "./types";

const SUBJECTS: Subject[] = ["English", "Math", "Geography", "Science", "Computer"];
const IDEAS = [
  { e: "🌱", q: "Why do plants need the sun?" },
  { e: "🍎", q: "Count to five with apples" },
  { e: "💻", q: "What is a computer?" },
];

const TIMEOUT_MSG = "The lesson took too long. Please try again.";
const FRIENDLY_ERR = "Oops! Something went wrong. Let's try again.";

export default function App() {
  const [dark, setDark] = useState(() => {
    const saved = localStorage.getItem("theme");
    return saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  });
  const [screen, setScreen] = useState<"home" | "loading" | "lesson" | "done" | "error" | "refused">("home");
  const [topic, setTopic] = useState("");
  const [subject, setSubject] = useState<Subject | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [history, setHistory] = useState<Lesson[]>([]);
  const [i, setI] = useState(0);
  const [ready, setReady] = useState(false);
  const [score, setScore] = useState(0);
  const [open, setOpen] = useState(() => localStorage.getItem("side") !== "closed");
  const [refusal, setRefusal] = useState<Refusal | null>(null);
  const [errMsg, setErrMsg] = useState("");
  const [skipped, setSkipped] = useState<number[]>([]);

  const abortRef = useRef<AbortController | null>(null);
  const reqIdRef = useRef(0);
  const skipLockRef = useRef(false);

  useEffect(() => { localStorage.setItem("side", open ? "open" : "closed"); }, [open]);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  useEffect(() => {
    return () => { abortRef.current?.abort(); };
  }, []);

  useEffect(() => { skipLockRef.current = false; }, [i, screen]);

  const play = (l: Lesson) => {
    setLesson(l); setI(0); setScore(0); setReady(false); setSkipped([]); setScreen("lesson");
  };
  const reset = () => {
    setTopic(""); setSubject(null); setScore(0); setSkipped([]); setScreen("home");
  };

  function cancelLoading() {
    abortRef.current?.abort();
    reqIdRef.current += 1;
    setScreen("home");
  }

  async function start(q?: string) {
    const t = (q ?? topic).trim();
    if (!t && !subject) return;
    setTopic(t);
    setScreen("loading");

    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const reqId = ++reqIdRef.current;

    try {
      const r = await fetchLesson(t, subject, ctrl.signal);
      if (reqId !== reqIdRef.current) return;
      if ("refused" in r) { setRefusal(r); setScreen("refused"); return; }
      setHistory((h) => [r, ...h.filter((x) => x.title !== r.title)].slice(0, 8));
      play(r);
    } catch (e) {
      if (reqId !== reqIdRef.current) return;
      if (e instanceof Error && e.name === "AbortError") return;
      const raw = e instanceof Error ? e.message : "";
      setErrMsg(raw === TIMEOUT_MSG ? TIMEOUT_MSG : FRIENDLY_ERR);
      setScreen("error");
    }
  }

  const graded = lesson
    ? countGraded(lesson.blocks.filter((_, idx) => !skipped.includes(idx)))
    : 0;
  const result = getResult(score, graded);
  const next = () => {
    if (!lesson) return;
    if (i + 1 >= lesson.blocks.length) setScreen("done");
    else { setI(i + 1); setReady(false); }
  };
  const skip = () => {
    if (!lesson || skipLockRef.current) return;
    skipLockRef.current = true;
    setSkipped((s) => (s.includes(i) ? s : [...s, i]));
    next();
  };

  return (
    <div className={"app" + (open ? "" : " collapsed")}>
      <aside className="side">
        <div className="brand">
          <span className="mark">✦</span><span className="lbl">Little Learners</span>
          <button className="collapse" onClick={() => setOpen(!open)} aria-label={open ? "Collapse sidebar" : "Expand sidebar"}>{open ? "«" : "»"}</button>
        </div>
        <button className="new" onClick={reset} title="New lesson"><span>＋</span><span className="lbl">New lesson</span></button>
        {open && history.length > 0 && (
          <nav className="recent">
            <h3>Recent</h3>
            {history.map((l) => (
              <button key={l.title} onClick={() => { setTopic(l.title); play(l); }}><span>{l.emoji}</span>{l.title}</button>
            ))}
          </nav>
        )}
      </aside>

      <main className="stage">
        <button className="theme" onClick={() => setDark(!dark)} aria-label="Switch between dark and light mode">
          {dark ? "☀️ Light" : "🌙 Dark"}
        </button>

        {screen === "home" && (
          <section className="home">
            <h1 className="greet">What shall we learn today?</h1>
            <div className="composer">
              <input value={topic} onChange={(e) => setTopic(e.target.value)} onKeyDown={(e) => e.key === "Enter" && start()}
                placeholder="Ask about anything you are curious about" aria-label="Topic" />
              <select className="subject" value={subject ?? ""} onChange={(e) => setSubject((e.target.value || null) as Subject | null)} aria-label="Subject">
                <option value="">Auto</option>
                {SUBJECTS.map((s) => <option key={s}>{s}</option>)}
              </select>
              <button className="send" disabled={!topic.trim() && !subject} onClick={() => start()} aria-label="Make my lesson">↑</button>
            </div>
            <ul className="ideas">
              {IDEAS.map((x) => (
                <li key={x.q}><button onClick={() => start(x.q)}><span>{x.e}</span>{x.q}</button></li>
              ))}
            </ul>
          </section>
        )}

        {screen !== "home" && (
          <div className="thread">
            <div className="bubble">{topic || subject}</div>
            <div className="row-a">
              <span className="avatar">✦</span>
              <div className="a-body">
                {screen === "loading" && (
                  <LoadingPanel onCancel={cancelLoading} />
                )}

                {screen === "refused" && refusal && (
                  <div className="card">
                    <h2>Let’s try something else</h2>
                    <p className="story">{refusal.message}</p>
                    <div className="chips">
                      {(refusal.suggestions?.length ? refusal.suggestions : IDEAS.map((x) => x.q)).map((q) => (
                        <button key={q} className="chip" onClick={() => start(q)}>{q}</button>
                      ))}
                    </div>
                  </div>
                )}

                {screen === "error" && (
                  <div className="card load-error">
                    <div className="load-error-mascot">
                      <Mascot mood="oops" size="md" />
                    </div>
                    <h2>We couldn’t make that lesson.</h2>
                    <p className="note">{errMsg || FRIENDLY_ERR}</p>
                    <div className="load-error-actions">
                      <button type="button" className="btn" onClick={() => start()}>Try again</button>
                      <button type="button" className="btn alt" onClick={() => setScreen("home")}>Back</button>
                    </div>
                  </div>
                )}

                {screen === "lesson" && lesson && (
                  <>
                    <div className="lesson-head">
                      <b>{lesson.emoji} {lesson.title}</b><span>{i + 1} of {lesson.blocks.length}</span>
                    </div>
                    <div className="bar"><div style={{ width: `${((i + 1) / lesson.blocks.length) * 100}%` }} /></div>
                    <BlockGuard key={i} onSkip={skip}>
                      <BlockView block={lesson.blocks[i]} onDone={(ok?: boolean) => { setReady(true); if (ok === true && isGraded(lesson.blocks[i].type)) setScore((s) => s + 1); }} />
                    </BlockGuard>
                    <button className="btn next" disabled={!ready} onClick={next}>{i + 1 >= lesson.blocks.length ? "Finish" : "Next"}</button>
                  </>
                )}

                {screen === "done" && lesson && (
                  <div className="card center done-card">
                    <motion.div className="hero-emoji" initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring" }}>🏆</motion.div>
                    <h2>{result.title}</h2>
                    <p className="story">{result.message}</p>
                    {graded > 0 && <p className="note">You got {score} out of {graded} on the first try.</p>}
                    <div className="stars" role="img" aria-label={`${result.stars} out of 3 stars`}>
                      {Array.from({ length: result.stars }, (_, k) => (
                        <span key={`f${k}`} className="star star-fill">⭐</span>
                      ))}
                      {Array.from({ length: 3 - result.stars }, (_, k) => (
                        <span key={`e${k}`} className="star star-empty" aria-hidden="true">⭐</span>
                      ))}
                    </div>
                    <div className="done-actions">
                      {result.stars < 3 && (
                        <button className="btn alt" onClick={() => play(lesson)}>Try this lesson again</button>
                      )}
                      <button className="btn" onClick={reset}>Learn something new</button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
