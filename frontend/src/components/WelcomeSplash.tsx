import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Logo } from "./Logo";

const SESSION_KEY = "ll-splash-seen";
/** Full welcome hold before transitioning into the app (5–6s). */
const HOLD_MS = 5500;
const FLOATERS = ["⭐", "📚", "✏️", "➕", "🔢", "🌈", "🧠", "✨"];

export function removeBootSplash() {
  const el = document.getElementById("boot-splash");
  if (el) el.hidden = true;
}

function animAllowed() {
  try {
    if (document.documentElement.dataset.anim === "off") return false;
    return !matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return true;
  }
}

function alreadySeen() {
  try {
    return sessionStorage.getItem(SESSION_KEY) === "1";
  } catch {
    return false;
  }
}

function markSeen() {
  try {
    sessionStorage.setItem(SESSION_KEY, "1");
  } catch {
    /* ignore */
  }
}

type Props = {
  /** Called once when the splash has finished (or was already skipped this session). */
  onDone: () => void;
};

/**
 * One-shot per tab session welcome overlay.
 * Pairs with #boot-splash in index.html so users never see the layout first.
 */
export function WelcomeSplash({ onDone }: Props) {
  const [show, setShow] = useState(() => !alreadySeen());
  const doneRef = useRef(false);
  const motionOn = animAllowed();

  const finish = () => {
    if (doneRef.current) return;
    doneRef.current = true;
    removeBootSplash();
    onDone();
  };

  useEffect(() => {
    // Hand off from HTML boot splash → React splash with no gap
    removeBootSplash();

    if (!show) {
      finish();
      return;
    }
    markSeen();
    const hold = motionOn ? HOLD_MS : 900;
    const t = setTimeout(() => setShow(false), hold);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- one-shot mount timer
  }, [show, motionOn]);

  return (
    <AnimatePresence onExitComplete={finish}>
      {show ? (
        <motion.div
          className="welcome-splash"
          role="dialog"
          aria-label="Welcome to Little Learners"
          aria-live="polite"
          initial={false}
          animate={{ opacity: 1 }}
          exit={motionOn ? { opacity: 0, scale: 1.03 } : { opacity: 0 }}
          transition={{ duration: motionOn ? 0.5 : 0.15, ease: "easeOut" }}
        >
          <div className="welcome-splash-bg" aria-hidden="true" />
          <div className="welcome-floaters" aria-hidden="true">
            {FLOATERS.map((e, i) => (
              <span
                key={i}
                className="welcome-floater"
                style={{
                  ["--i" as string]: i,
                  ["--x" as string]: `${8 + (i % 4) * 24}%`,
                  ["--y" as string]: `${12 + Math.floor(i / 4) * 50 + (i % 2) * 10}%`,
                }}
              >
                {e}
              </span>
            ))}
          </div>
          <motion.div
            className="welcome-splash-inner"
            initial={motionOn ? { opacity: 0, scale: 0.9, y: 12 } : false}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={
              motionOn
                ? { type: "spring", stiffness: 240, damping: 20, delay: 0.05 }
                : { duration: 0 }
            }
          >
            <Logo size="lg" />
            <motion.h1
              className="welcome-title"
              initial={motionOn ? { opacity: 0, y: 10 } : false}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: motionOn ? 0.2 : 0, duration: 0.35 }}
            >
              Little Learners
            </motion.h1>
            <motion.p
              className="welcome-tagline"
              initial={motionOn ? { opacity: 0, y: 8 } : false}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: motionOn ? 0.35 : 0, duration: 0.35 }}
            >
              Where Little Minds Grow!
            </motion.p>
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
