// The club ball, straight after the stadium. Its copy sinks back as the ball breaks into
// the ranking.
import { lazy, Suspense, useEffect, useRef, useState } from "react";
// three.js loads after the text is up
const LeagueBall = lazy(() => import("../components/LeagueBall.jsx"));

function Copy({ text }) {
  const [done, setDone] = useState(false);
  return (
    <button onClick={() => navigator.clipboard?.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1400); }, () => {})}
      className="flex h-9 items-center gap-3 border border-line2 bg-raised/70 px-3 font-mono text-[13px] text-text2 hover:text-text" aria-label={`Copy ${text}`}>
      {text}<span className="text-text3" aria-hidden="true">{done ? "copied" : "⧉"}</span>
      <span className="sr-only" aria-live="polite">{done ? "Copied" : ""}</span>
    </button>
  );
}

export default function Hero({ data }) {
  const box = useRef(null), track = useRef(null);
  const m = data.meta;
  // the copy rises in when the section first reaches the screen
  const [in_, setIn] = useState(false);
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setIn(true); io.disconnect(); } }, { threshold: 0.2 });
    io.observe(track.current); return () => io.disconnect();
  }, []);
  const rise = (d) => ({ transition: `opacity 1s ${d}s, transform 1.2s cubic-bezier(.2,.7,.1,1) ${d}s, filter 1s ${d}s`,
    opacity: in_ ? 1 : 0, transform: in_ ? "none" : "translateY(24px)", filter: in_ ? "none" : "blur(8px)" });
  return (
    <section ref={track} id="clubs" className="relative h-[270vh]">
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <Suspense fallback={null}><LeagueBall data={data} track={track} heroText={box} /></Suspense>
        <div className="pointer-events-none relative flex h-full flex-col justify-center max-lg:justify-start max-lg:pt-28">
          <div ref={box} className="page pointer-events-auto origin-top-left will-change-transform lg:pointer-events-none">
            <h2 style={rise(0)} className="max-w-[min(1180px,46vw)] font-display text-[clamp(56px,7vw,124px)] leading-[0.88] max-lg:max-w-none">
              Every club, rated for gameweek {m.gw}.
            </h2>
            <p style={rise(0.1)} className="mt-6 max-w-[440px] text-[16px] leading-relaxed text-text2">
              Each panel is a club, and the ring around it shows how hard the next fixture is. Drag the ball to spin it, then scroll to break it into the ranking.
            </p>
            <div style={rise(0.2)} className="pointer-events-auto mt-7 flex flex-wrap items-center gap-3 max-sm:hidden">
              <Copy text="python run_pipeline.py" />
              <span className="text-[13px] text-text3">Data from the official FPL API and the Vaastav archive, {data.analysis.rows.toLocaleString("en-US")} rows.</span>
            </div>
          </div>
        </div>
        <div className="absolute inset-x-0 bottom-7 text-center text-[12px] text-text3">Drag the ball to spin it. Scroll to break it into the ranking.</div>
      </div>
    </section>
  );
}
