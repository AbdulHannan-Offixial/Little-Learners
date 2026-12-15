import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { fetchLesson } from "./api";
import { BackgroundLayer } from "./components/BackgroundLayer";
import { BlockGuard } from "./components/BlockGuard";
import { BlockView } from "./components/Blocks";
import { Confetti } from "./components/Confetti";
import { LoadingPanel } from "./components/LoadingPanel";
import { Logo } from "./components/Logo";
import { SendButton } from "./components/SendButton";
import { SettingsPanel } from "./components/SettingsPanel";
import { WelcomeSplash } from "./components/WelcomeSplash";
import { Mascot } from "./components/shell/Mascot";
import { subjectAccent } from "./lib/theme";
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

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning, little learner!";
  if (h < 17) return "Good afternoon, little learner!";
  return "Good evening, little learner!";
}

const screenMotion = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -8 },
  transition: { duration: 0.22 },
};

export default function App() {
  const [screen, setScreen] = useState<"home" | "loading" | "lesson" | "done" | "error" | "refused">("home");
  const [topic, setTopic] = useState("");
  const [subject, setSubject] = useState<Subject | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [history, setHistory] = useState<Lesson[]>([]);
  const [i, setI] = useState(0);
  const [ready, setReady] = useState(false);
  const [score, setScore] = useState(0);
  const [open, setOpen] = useState(() => localStorage.getItem("side") !== "closed");
  const [drawer, setDrawer] = useState(false);
  const [refusal, setRefusal] = useState<Refusal | null>(null);
  const [errMsg, setErrMsg] = useState("");
  const [skipped, setSkipped] = useState<number[]>([]);
  const [hi, setHi] = useState(greeting);
  const [splashDone, setSplashDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const abortRef = useRef<AbortController | null>(null);
  const reqIdRef = useRef(0);
  const skipLockRef = useRef(false);
  const menuBtnRef = useRef<HTMLButtonElement>(null);
  const onSplashDone = useCallback(() => setSplashDone(true), []);

  useEffect(() => { localStorage.setItem("side", open ? "open" : "closed"); }, [open]);

  useEffect(() => {
    return () => { abortRef.current?.abort(); };
  }, []);

  useEffect(() => { skipLockRef.current = false; }, [i, screen]);

  useEffect(() => {
    setHi(greeting());
  }, []);

  useEffect(() => {
    if (!drawer) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setDrawer(false);
        menuBtnRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawer]);

  const animOn = () => document.documentElement.dataset.anim !== "off";

  const play = (l: Lesson) => {
    setLesson(l); setI(0); setScore(0); setReady(false); setSkipped([]); setScreen("lesson");
  };
  const reset = () => {
    setTopic(""); setSubject(null); setScore(0); setSkipped([]); setDrawer(false); setScreen("home");
  };

  function cancelLoading() {
    abortRef.current?.abort();
    reqIdRef.current += 1;
    setBusy(false);
    setScreen("home");
  }

  async function start(q?: string) {
    const t = (q ?? topic).trim();
    if ((!t && !subject) || busy) return;
    setTopic(t);
    setDrawer(false);
    setBusy(true);

    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const reqId = ++reqIdRef.current;

    // Start the request immediately; keep the send button in a loading state briefly
    // so the spinner is visible before the LoadingPanel takes over.
    const pending = fetchLesson(t, subject, ctrl.signal);
    const beat = animOn() ? 420 : 0;
    if (beat) await new Promise((r) => setTimeout(r, beat));
    if (reqId !== reqIdRef.current) return;
    setScreen("loading");

    try {
      const r = await pending;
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
    } finally {
      if (reqId === reqIdRef.current) setBusy(false);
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

  const closeDrawer = () => {
    setDrawer(false);
    menuBtnRef.current?.focus();
  };

  const recentList = (inDrawer: boolean) =>
    history.length > 0 && (open || inDrawer) ? (
      <nav className="recent">
        <h3>Recent</h3>
        {history.map((l) => {
          const acc = subjectAccent(l.subject);
          return (
            <button
              key={l.title}
              type="button"
              onClick={() => { setTopic(l.title); setDrawer(false); play(l); }}
            >
              <span className="recent-dot" style={{ background: acc.token }} aria-hidden="true" />
              <span aria-hidden="true">{l.emoji}</span>
              {l.title}
            </button>
          );
        })}
      </nav>
    ) : null;

  const motionProps = animOn()
    ? screenMotion
    : { initial: false, animate: { opacity: 1, y: 0 }, exit: { opacity: 1 }, transition: { duration: 0 } };

  const blockMotion = animOn()
    ? {
        initial: { opacity: 0, x: 16 },
        animate: { opacity: 1, x: 0 },
        exit: { opacity: 0, x: -12 },
        transition: { duration: 0.2 },
      }
    : { initial: false, animate: { opacity: 1, x: 0 }, exit: { opacity: 1 }, transition: { duration: 0 } };

  const lessonAcc = lesson ? subjectAccent(lesson.subject) : null;

  return (
    <>
      <WelcomeSplash onDone={onSplashDone} />
      {!splashDone ? null : (
    <div className={"app" + (open ? "" : " collapsed")}>
      <BackgroundLayer />

      <aside className="side">
        <div className="brand">
          <Logo size="md" wordmark={open} />
          <button
            type="button"
            className="collapse"
            onClick={() => setOpen(!open)}
            aria-label={open ? "Collapse sidebar" : "Expand sidebar"}
          >
            {open ? "«" : "»"}
          </button>
        </div>
        <button type="button" className="new" onClick={reset} title="New lesson">
          <span aria-hidden="true">＋</span>
          <span className="lbl">New lesson</span>
        </button>
        {recentList(false)}
      </aside>

      <header className="topbar">
        <button
          ref={menuBtnRef}
          type="button"
          className="topbar-menu"
          aria-label="Open menu"
          aria-expanded={drawer}
          onClick={() => setDrawer(true)}
        >
          <span aria-hidden="true">☰</span>
        </button>
        <Logo size="sm" />
        <div className="topbar-settings">
          <SettingsPanel />
        </div>
      </header>

      {drawer ? (
        <div className="drawer-root">
          <button type="button" className="drawer-backdrop" aria-label="Close menu" onClick={closeDrawer} />
          <div className="drawer" role="dialog" aria-modal="true" aria-label="Menu">
            <div className="drawer-head">
              <Logo size="sm" wordmark />
              <button type="button" className="drawer-close" aria-label="Close menu" onClick={closeDrawer}>
                ✕
              </button>
            </div>
            <button type="button" className="new" onClick={reset}>
              <span aria-hidden="true">＋</span>
              <span className="lbl">New lesson</span>
            </button>
            {recentList(true)}
          </div>
        </div>
      ) : null}

      <main className="stage">
        <div className="stage-settings">
          <SettingsPanel />
        </div>

        <AnimatePresence mode="wait">
          {screen === "home" && (
            <motion.section key="home" className="home" {...motionProps}>
              <div className="home-hero">
                <Logo size="lg" interactive />
                <h1 className="greet">
                  <span className="greet-wave" aria-hidden="true">👋</span>
                  {hi}
                </h1>
                <p className="greet-sub">What shall we learn today?</p>
              </div>
              <div className="composer">
                <input
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !busy) start();
                  }}
                  placeholder="Ask about anything you are curious about"
                  aria-label="Topic"
                  disabled={busy}
                />
                <SendButton
                  disabled={!topic.trim() && !subject}
                  loading={busy}
                  onClick={() => start()}
                />
              </div>
              <div className="subject-picker" role="group" aria-label="Subject">
                <button
                  type="button"
                  className={"subject-chip" + (subject === null ? " on" : "")}
                  aria-pressed={subject === null}
                  onClick={() => setSubject(null)}
                >
                  <span aria-hidden="true">✨</span> Auto
                </button>
                {SUBJECTS.map((s) => {
                  const acc = subjectAccent(s);
                  return (
                    <button
                      key={s}
                      type="button"
                      className={"subject-chip" + (subject === s ? " on" : "")}
                      aria-pressed={subject === s}
                      style={{ ["--sub" as string]: acc.token }}
                      onClick={() => setSubject(s)}
                    >
                      <span aria-hidden="true">{acc.emoji}</span>
                      {acc.label}
                    </button>
                  );
                })}
              </div>
              <ul className="ideas">
                {IDEAS.map((x, idx) => (
                  <li key={x.q} style={{ ["--i" as string]: idx }}>
                    <button type="button" className="idea-card" disabled={busy} onClick={() => start(x.q)}>
                      <span aria-hidden="true">{x.e}</span>
                      {x.q}
                    </button>
                  </li>
                ))}
              </ul>
            </motion.section>
          )}

          {screen !== "home" && (
            <motion.div key={screen === "lesson" || screen === "done" ? "thread" : screen} className="thread" {...motionProps}>
              <div className="bubble">{topic || subject}</div>
              <div className="row-a">
                <span className="avatar-wrap">
                  <Logo size="sm" />
                </span>
                <div className="a-body">
                  {screen === "loading" && (
                    <LoadingPanel onCancel={cancelLoading} />
                  )}

                  {screen === "refused" && refusal && (
                    <div className="card refused-card">
                      <h2>Let’s try something else</h2>
                      <p className="story">{refusal.message}</p>
                      <div className="idea-grid">
                        {(refusal.suggestions?.length ? refusal.suggestions : IDEAS.map((x) => x.q)).map((q) => (
                          <button key={q} type="button" className="idea-card" onClick={() => start(q)}>{q}</button>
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
                        {lessonAcc && (
                          <span className="subject-pill" style={{ ["--sub" as string]: lessonAcc.token }}>
                            <span aria-hidden="true">{lessonAcc.emoji}</span>
                            {lessonAcc.label}
                          </span>
                        )}
                        <b className="lesson-title">{lesson.emoji} {lesson.title}</b>
                        <span className="lesson-count">{i + 1} of {lesson.blocks.length}</span>
                      </div>
                      <div
                        className="progress-segs"
                        role="progressbar"
                        aria-valuemin={1}
                        aria-valuemax={lesson.blocks.length}
                        aria-valuenow={i + 1}
                        aria-label={`Step ${i + 1} of ${lesson.blocks.length}`}
                      >
                        {lesson.blocks.map((_, bi) => (
                          <span
                            key={bi}
                            className={
                              "progress-seg" +
                              (bi < i ? " done" : "") +
                              (bi === i ? " current" : "")
                            }
                            aria-hidden="true"
                          />
                        ))}
                      </div>
                      <AnimatePresence mode="wait">
                        <motion.div key={i} {...blockMotion}>
                          <BlockGuard key={i} onSkip={skip}>
                            <BlockView
                              block={lesson.blocks[i]}
                              onDone={(ok?: boolean) => {
                                setReady(true);
                                if (ok === true && isGraded(lesson.blocks[i].type)) setScore((s) => s + 1);
                              }}
                            />
                          </BlockGuard>
                        </motion.div>
                      </AnimatePresence>
                      <button type="button" className="btn next" disabled={!ready} onClick={next}>
                        {i + 1 >= lesson.blocks.length ? "Finish" : "Next"}
                      </button>
                    </>
                  )}

                  {screen === "done" && lesson && (
                    <div className="card center done-card">
                      <Confetti stars={result.stars} />
                      <div className="done-logo">
                        <Logo size="sm" />
                      </div>
                      <motion.div
                        className="hero-emoji"
                        initial={animOn() ? { scale: 0 } : false}
                        animate={{ scale: 1 }}
                        transition={{ type: "spring", stiffness: 260, damping: 14 }}
                      >
                        🏆
                      </motion.div>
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
                          <button type="button" className="btn alt" onClick={() => play(lesson)}>Try this lesson again</button>
                        )}
                        <button type="button" className="btn" onClick={reset}>Learn something new</button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
      )}
    </>
  );
}
