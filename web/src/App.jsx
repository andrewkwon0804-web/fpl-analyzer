import { lazy, Suspense, useCallback, useState } from "react";
import { useSiteData } from "./lib/data.js";
import GlyphField from "./components/GlyphField.jsx";
// three.js is large, so the stack loads after the first screen is up
const PipelineStack = lazy(() => import("./components/PipelineStack.jsx"));
const PlayerMarket = lazy(() => import("./components/PlayerMarket.jsx"));
const Matchday = lazy(() => import("./components/Matchday.jsx"));
import Nav from "./components/Nav.jsx";
import Command from "./components/Command.jsx";
import { PopProvider, usePop } from "./components/Popover.jsx";
import Hero from "./sections/Hero.jsx";
import Record from "./sections/Record.jsx";
import { Findings, FAQ, Closing, Footer } from "./sections/Rest.jsx";

// Shown while site.json loads: the same layout in grey blocks, so nothing jumps when data arrives.
function Skeleton() {
  return (
    <div className="page flex h-[100svh] flex-col justify-end pb-14" aria-busy="true" aria-label="Loading">
      <div className="skel h-[clamp(80px,13vw,240px)] w-3/4" />
      <div className="skel mt-6 h-5 w-[min(560px,90%)]" />
    </div>
  );
}

function Page({ data }) {
  const [cmd, setCmd] = useState(false);
  const { open } = usePop();
  // From the command menu: open the player's chip if he's on screen, otherwise near the top of the page.
  const onPlayer = useCallback((p) => {
    const el = [...document.querySelectorAll(`[data-pid="${p.id}"]`)].find((e) => !e.closest("[aria-hidden]") && e.getBoundingClientRect().width);
    open(p, el || document.querySelector("header"), `Ranked #${data.players.indexOf(p) + 1} of ${data.players.length} by predicted points.`);
  }, [data, open]);
  return (
    <>
      <Nav onCommand={() => setCmd(true)} />
      <Command data={data} open={cmd} setOpen={setCmd} onPlayer={onPlayer} />
      <main className="relative z-10">
        <Suspense fallback={<section id="top" className="h-[360vh]" />}><Matchday data={data} /></Suspense>
        <Hero data={data} />
        <Suspense fallback={<section id="how" className="h-[420vh]" />}><PipelineStack data={data} /></Suspense>
        <Suspense fallback={<section id="market" className="h-[330vh]" />}><PlayerMarket data={data} /></Suspense>
        <Record data={data} />
        <Findings data={data} />
        <FAQ data={data} />
        <Closing data={data} />
        <Footer data={data} />
      </main>
    </>
  );
}

export default function App() {
  const { data, error } = useSiteData();
  return (
    <>
      <GlyphField />
      {error ? (
        <p className="page relative z-10 pt-40 text-text2">Couldn't load the predictions ({error}). Refresh the page to try again.</p>
      ) : !data ? (
        <div className="relative z-10"><Skeleton /></div>
      ) : (
        <PopProvider data={data}><Page data={data} /></PopProvider>
      )}
    </>
  );
}
