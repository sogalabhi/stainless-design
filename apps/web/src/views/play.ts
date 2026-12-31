import { useCallback, useEffect, useRef, useState } from "react";

/** True when the reader asked for less motion, or when the browser cannot say. */
export function prefersStill(): boolean {
  return typeof window === "undefined" || typeof window.matchMedia !== "function" || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Runs a 0 to 1 share along the engine's frames, for the play buttons. The start is slow, because first yield comes
 * early on the track. With reduced motion it goes straight to the end.
 */
export function usePlay(set: (share: number) => void, duration = 3200) {
  const [playing, setPlaying] = useState(false);
  const request = useRef<number | null>(null);
  const stop = useCallback(() => {
    if (request.current !== null) cancelAnimationFrame(request.current);
    request.current = null;
    setPlaying(false);
  }, []);
  const play = useCallback(() => {
    stop();
    if (prefersStill()) return set(1);
    let start: number | null = null;
    const tick = (now: number) => {
      start ??= now;
      const t = Math.min(1, (now - start) / duration);
      set(t ** 1.7);
      if (t < 1) request.current = requestAnimationFrame(tick);
      else {
        request.current = null;
        setPlaying(false);
      }
    };
    setPlaying(true);
    set(0);
    request.current = requestAnimationFrame(tick);
  }, [duration, set, stop]);
  useEffect(() => () => { if (request.current !== null) cancelAnimationFrame(request.current); }, []);
  return { playing, play, stop };
}
