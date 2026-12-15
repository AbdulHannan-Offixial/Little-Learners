import { useCallback, useRef, useState } from "react";

type Status = "idle" | "wrong" | "correct";

/**
 * Shared answer state for a graded block.
 * correct() calls onDone(firstTry) exactly once (safe under React Strict Mode).
 */
export function useBlockState(onDone: (firstTry: boolean) => void) {
  const [status, setStatus] = useState<Status>("idle");
  const [attempts, setAttempts] = useState(0);
  const [firstTry, setFirstTry] = useState(true);

  const attemptsRef = useRef(0);
  const statusRef = useRef<Status>("idle");
  const doneRef = useRef(false);
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;

  const wrong = useCallback(() => {
    if (statusRef.current === "correct") return;
    attemptsRef.current += 1;
    statusRef.current = "wrong";
    setAttempts(attemptsRef.current);
    setStatus("wrong");
    setFirstTry(false);
  }, []);

  const correct = useCallback(() => {
    if (statusRef.current === "correct") return;
    const wasFirst = attemptsRef.current === 0;
    attemptsRef.current += 1;
    statusRef.current = "correct";
    setAttempts(attemptsRef.current);
    setFirstTry(wasFirst);
    setStatus("correct");
    if (!doneRef.current) {
      doneRef.current = true;
      onDoneRef.current(wasFirst);
    }
  }, []);

  const reset = useCallback(() => {
    attemptsRef.current = 0;
    statusRef.current = "idle";
    doneRef.current = false;
    setAttempts(0);
    setStatus("idle");
    setFirstTry(true);
  }, []);

  return { status, attempts, firstTry, wrong, correct, reset };
}
