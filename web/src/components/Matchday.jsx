// Matchday: the first screen. The model's eleven for the coming gameweek on a floodlit pitch.
//
// On load the stadium is dark; the four floodlight towers switch on one after another, then
// each player rises in a beam of light as tall as his predicted points. The section is
// pinned while you scroll, starting on a low broadcast camera along the touchline.
// Scrolling cranes the camera up into a top-down tactics view, where the formation lines
// draw in and the predicted total adds up. Click a player for his next five gameweeks.
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { reduced } from "../lib/motion.js";
import { usePop } from "./Popover.jsx";
import Finder from "./Finder.jsx";

const POS_HEX = { GK: "#F5C451", DEF: "#6F95FF", MID: "#38E1A8", FWD: "#FF7A8A" };
const L = 10.5, W = 6.8; // pitch length and width, 1 unit = 10 metres
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (x) => { x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10); };
const span = (p, a, b) => smooth((p - a) / (b - a));

// mown grass with markings, drawn once onto a canvas
export function grass() {
  const S = 2048, c = document.createElement("canvas"); c.width = S; c.height = Math.round((S * W) / L);
  const x = c.getContext("2d"), H = c.height, k = S / L;
  for (let i = 0; i < 18; i++) { x.fillStyle = i % 2 ? "#14522f" : "#186138"; x.fillRect((i * S) / 18, 0, S / 18 + 1, H); }
  // a little noise so the grass isn't flat
  const img = x.getImageData(0, 0, S, H);
  for (let i = 0; i < img.data.length; i += 4) { const n = (Math.random() - 0.5) * 10; img.data[i] += n; img.data[i + 1] += n; img.data[i + 2] += n; }
  x.putImageData(img, 0, 0);
  // vignette: the floodlights land on the middle
  const v = x.createRadialGradient(S / 2, H / 2, H * 0.2, S / 2, H / 2, S * 0.62);
  v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.45)"); x.fillStyle = v; x.fillRect(0, 0, S, H);
  x.strokeStyle = "rgba(240,255,245,.85)"; x.lineWidth = 0.12 * k;
  const m = 0.25 * k, px = (u) => m + u * (S - 2 * m), py = (u) => m + u * (H - 2 * m);
  x.strokeRect(m, m, S - 2 * m, H - 2 * m);
  x.beginPath(); x.moveTo(S / 2, m); x.lineTo(S / 2, H - m); x.stroke();
  x.beginPath(); x.arc(S / 2, H / 2, 0.915 * k, 0, 7); x.stroke();
  x.fillStyle = "rgba(240,255,245,.85)"; x.beginPath(); x.arc(S / 2, H / 2, 0.06 * k, 0, 7); x.fill();
  [0, 1].forEach((side) => {
    const bx = side ? S - m : m, dir = side ? -1 : 1;
    x.strokeRect(side ? bx - 1.65 * k : bx, py(0.5) - 2.015 * k, 1.65 * k, 4.03 * k);
    x.strokeRect(side ? bx - 0.55 * k : bx, py(0.5) - 0.915 * k, 0.55 * k, 1.83 * k);
    x.beginPath(); x.arc(bx + dir * 1.1 * k, py(0.5), 0.06 * k, 0, 7); x.fill();
    x.beginPath(); x.arc(bx + dir * 1.1 * k, py(0.5), 0.915 * k, side ? Math.PI - 0.93 : -0.93, side ? Math.PI + 0.93 : 0.93); x.stroke();
  });
  void px;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// a soft vertical gradient for light beams and floodlight cones
export function beamTexture() {
  const c = document.createElement("canvas"); c.width = 4; c.height = 128; const x = c.getContext("2d");
  const g = x.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(0.6, "rgba(255,255,255,.35)"); g.addColorStop(1, "rgba(255,255,255,1)");
  x.fillStyle = g; x.fillRect(0, 0, 4, 128); return new THREE.CanvasTexture(c);
}

export default function Matchday({ data }) {
  const wrap = useRef(null), mount = useRef(null), labels = useRef([]), anchor = useRef(null), lines = useRef(null), total = useRef(null);
  const [step, setStep] = useState(0);
  const { open } = usePop();
  const xi = useMemo(() => data.players.filter((p) => p.xi), [data]);
  const formation = ["DEF", "MID", "FWD"].map((pos) => xi.filter((p) => p.pos === pos).length).join("-");
  const cap = xi.find((p) => p.id === data.captain) || xi[0];
  const sum = xi.reduce((s, p) => s + p.pred, 0) + cap.pred;

  // attacking left to right: keeper on the left, a line per position
  const placed = useMemo(() => {
    const lineX = { GK: -4.45, DEF: -2.7, MID: -0.35, FWD: 2.3 };
    return Object.keys(lineX).flatMap((pos) => {
      const row = xi.filter((p) => p.pos === pos).sort((a, b) => b.pred - a.pred);
      const order = row.map((_, i) => (i % 2 ? (row.length - 1) / 2 + Math.ceil(i / 2) : (row.length - 1) / 2 - i / 2));
      return row.map((p, i) => ({ p, x: lineX[pos] + (pos === "MID" && row.length > 3 && (order[i] === 0 || order[i] === row.length - 1) ? 0.45 : 0), z: row.length === 1 ? 0 : ((order[i] / (row.length - 1)) - 0.5) * (W - 1.6) }));
    });
  }, [xi]);

  useEffect(() => {
    const el = mount.current, section = wrap.current;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.9;
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0x05100b, 24, 46);
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 120);
    const hemi = new THREE.HemisphereLight(0xbfd6ff, 0x0a120d, 0.18); scene.add(hemi);

    // pitch, surround and stands
    const pitch = new THREE.Mesh(new THREE.PlaneGeometry(L, W), new THREE.MeshStandardMaterial({ map: grass(), roughness: 0.95 }));
    pitch.rotation.x = -Math.PI / 2; scene.add(pitch);
    const apron = new THREE.Mesh(new THREE.PlaneGeometry(L + 2.4, W + 2.4), new THREE.MeshStandardMaterial({ color: 0x0d2118, roughness: 1 }));
    apron.rotation.x = -Math.PI / 2; apron.position.y = -0.005; scene.add(apron);
    const standMat = new THREE.MeshStandardMaterial({ color: 0x0c0f13, roughness: 0.8, metalness: 0.2 });
    const crowd = [];
    [[0, -W / 2 - 1.2, L + 2.4, Math.PI], [L / 2 + 1.2, 0, W + 2.4, Math.PI / 2], [-L / 2 - 1.2, 0, W + 2.4, -Math.PI / 2]].forEach(([x, z, len, ry]) => {
      const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry;
      for (let tier = 0; tier < 7; tier++) {
        const step = new THREE.Mesh(new THREE.BoxGeometry(len + tier * 0.7, 0.22, 0.42), standMat);
        step.position.set(0, 0.11 + tier * 0.24, tier * 0.36); g.add(step);
        for (let s = 0; s < len * 9; s++) crowd.push({ g, x: (Math.random() - 0.5) * (len + tier * 0.7), y: 0.3 + tier * 0.24, z: tier * 0.36 - 0.1 });
      }
      scene.add(g);
    });
    // the crowd: tiny lights in the stands, a few flickering like phone cameras
    const crowdGeo = new THREE.BufferGeometry(), cp = new Float32Array(crowd.length * 3), cc = new Float32Array(crowd.length * 3), v = new THREE.Vector3();
    scene.updateMatrixWorld(true);
    crowd.forEach((c, i) => {
      v.set(c.x, c.y, c.z).applyMatrix4(c.g.matrixWorld); cp.set([v.x, v.y, v.z], i * 3);
      const tone = Math.random(); const col = tone < 0.5 ? [0.35, 0.4, 0.5] : tone < 0.8 ? [0.6, 0.62, 0.66] : [0.2, 0.75, 0.55];
      cc.set(col.map((q) => q * (0.3 + Math.random() * 0.4)), i * 3);
    });
    crowdGeo.setAttribute("position", new THREE.BufferAttribute(cp, 3)); crowdGeo.setAttribute("color", new THREE.BufferAttribute(cc, 3));
    const crowdPts = new THREE.Points(crowdGeo, new THREE.PointsMaterial({ size: 0.05, vertexColors: true, transparent: true, opacity: 0.9, toneMapped: false }));
    scene.add(crowdPts);
    const flashes = Array.from({ length: 14 }, () => { const m = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 8), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, transparent: true })); m.userData.t = Math.random() * 5; scene.add(m); return m; });

    // floodlights: four towers with a bright bank and a faint cone of light
    const beamTex = beamTexture(), towers = [];
    [[-1, -1], [-1, 1], [1, -1], [1, 1]].forEach(([sx, sz]) => {
      const base = new THREE.Vector3(sx * (L / 2 + 2.6), 0, sz * (W / 2 + 2.4));
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 5.6, 8), standMat); pole.position.copy(base).setY(2.8); scene.add(pole);
      const bank = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.5, 0.08), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }));
      bank.position.copy(base).setY(5.7); bank.lookAt(0, 0, 0); scene.add(bank);
      const spot = new THREE.SpotLight(0xf2f6ff, 18, 30, 0.6, 0.8, 1.6); spot.position.copy(bank.position); spot.target.position.set(-sx * 1.2, 0, -sz * 0.8); scene.add(spot, spot.target);
      towers.push({ spot, bank });
    });

    // the eleven
    const players = placed.map(({ p, x, z }) => {
      const g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const col = new THREE.Color(POS_HEX[p.pos]);
      const disc = new THREE.Mesh(new THREE.CircleGeometry(0.26, 40), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.2 }));
      disc.rotation.x = -Math.PI / 2; disc.position.y = 0.01; g.add(disc);
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.26, 0.3, 48), new THREE.MeshBasicMaterial({ color: col, toneMapped: false }));
      ring.rotation.x = -Math.PI / 2; ring.position.y = 0.012; g.add(ring);
      const h = 0.25 + p.pred * 0.2;
      const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.11, 1, 20, 1, true), new THREE.MeshBasicMaterial({ map: beamTex, color: col, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, opacity: 0.55 }));
      beam.material.map.rotation = Math.PI; g.add(beam);
      const core = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1, 8), new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(1.6), toneMapped: false })); g.add(core);
      const tip = new THREE.Mesh(new THREE.SphereGeometry(0.07, 20, 20), new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(1.5), toneMapped: false })); g.add(tip);
      let band = null;
      if (p.id === data.captain) {
        band = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.018, 8, 64), new THREE.MeshBasicMaterial({ color: 0xffd36b, toneMapped: false }));
        band.rotation.x = -Math.PI / 2; band.position.y = 0.03; g.add(band);
      }
      const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, h + 0.4, 10), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.y = (h + 0.4) / 2; hit.userData.p = p; g.add(hit);
      return { g, beam, core, tip, band, h, hit, p, disc };
    });

    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.55, 0.45, 0.82); composer.addPass(bloom);
    composer.addPass(new OutputPass());
    let Wd = 1, Hd = 1;
    const size = () => { Wd = el.clientWidth; Hd = el.clientHeight; renderer.setSize(Wd, Hd); composer.setSize(Wd, Hd); bloom.setSize(Wd, Hd); camera.aspect = Wd / Hd; camera.updateProjectionMatrix(); };
    size(); addEventListener("resize", size);

    const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(), hits = players.map((q) => q.hit);
    let mouse = null, hovered = null;
    const local = (e) => { const b = el.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
    const pick = () => {
      if (!mouse) return null;
      ptr.set((mouse[0] / Wd) * 2 - 1, -(mouse[1] / Hd) * 2 + 1); ray.setFromCamera(ptr, camera);
      return ray.intersectObjects(hits, false)[0]?.object.userData.p || null;
    };
    const move = (e) => { mouse = local(e); };
    const click = (e) => {
      mouse = local(e); const p = pick();
      if (p) { const a = anchor.current; a.style.left = `${mouse[0]}px`; a.style.top = `${mouse[1]}px`; open(p, a, `${p.id === data.captain ? "Captain. " : ""}Ranked #${data.rank[p.id]} of ${data.players.length} by predicted points.`); }
    };
    el.addEventListener("pointermove", move); el.addEventListener("click", click); el.addEventListener("pointerleave", () => { mouse = null; });

    const proj = new THREE.Vector3(), camPos = new THREE.Vector3(), look = new THREE.Vector3(), up = new THREE.Vector3();
    let raf = 0, last = 0, p = 0, t = 0, intro = reduced ? 99 : 0;
    const frame = (now) => {
      const dt = Math.min(0.1, (now - (last || now)) / 1000); last = now; t += dt; intro += dt;
      const r = section.getBoundingClientRect();
      const goal = clamp(-r.top / Math.max(1, r.height - innerHeight));
      p += (goal - p) * (reduced ? 1 : 1 - Math.exp(-dt * 5));
      const onScreen = r.bottom > 0 && r.top < innerHeight && !document.hidden;
      if (onScreen) {
        const narrow = Wd < 820;
        // lights on: each tower clunks on with a short flicker, a third of a second apart
        let lit = 0;
        towers.forEach(({ spot, bank }, i) => {
          const at = intro - 0.5 - i * 0.38;
          const on = at < 0 ? 0 : at < 0.18 ? (Math.floor(at / 0.045) % 2 ? 0.25 : 1) : 1;
          const warm = clamp(at / 1.2);
          spot.intensity = 18 * on * (0.55 + 0.45 * warm); bank.material.color.setScalar(on * (0.4 + 0.6 * warm) + 0.04);
          lit += on / 4;
        });
        hemi.intensity = 0.03 + 0.15 * lit; crowdPts.material.opacity = 0.25 + 0.65 * lit;
        const rise = Math.max(span(p, 0, 0.18), clamp((intro - 2.2) / 1.6)), crane = span(p, 0.3, 0.68), draw = span(p, 0.62, 0.85);
        // broadcast: low on the near touchline, panning slowly along it
        const pan = reduced ? 0 : Math.sin(t * 0.12) * 0.9 + (p - 0.15) * 3;
        const bx = -0.6 + pan, broadcast = new THREE.Vector3(bx - (narrow ? 4 : 6.5), narrow ? 4.6 : 3.6, W / 2 + (narrow ? 9.5 : 6));
        const top = new THREE.Vector3(narrow ? 3.4 : -2.4, narrow ? 30 : 16.5, 0.01);
        camPos.copy(broadcast).lerp(top, crane);
        // arc up and over rather than sliding through the pitch
        camPos.z += Math.sin(crane * Math.PI) * 2.5;
        camera.position.copy(camPos);
        look.set((bx * 0.6 + 0.8) * (1 - crane) + (narrow ? 3.4 : -2.4) * crane, 0.2 * (1 - crane), -0.4 * (1 - crane));
        // on a phone the tactics view turns the pitch upright
        up.set(0, 1, 0).lerp(narrow ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, -1), crane).normalize();
        camera.up.copy(up); camera.lookAt(look);

        hovered = pick();
        players.forEach((q, i) => {
          const k = smooth(clamp(rise * 1.5 - i * 0.04));
          const h = q.h * k * (1 - 0.55 * crane) * (hovered === q.p ? 1.12 : 1);
          q.beam.scale.set(1, Math.max(0.001, h), 1); q.beam.position.y = h / 2;
          q.core.scale.set(1, Math.max(0.001, h), 1); q.core.position.y = h / 2;
          q.tip.position.y = h; q.tip.visible = k > 0.02;
          q.disc.material.opacity = 0.12 + 0.18 * k + (hovered === q.p ? 0.3 : 0);
          if (q.band) { q.band.rotation.z = t * 0.8; q.band.scale.setScalar(1 + Math.sin(t * 3) * 0.04); }
          const lab = labels.current[i];
          if (lab) {
            proj.set(q.g.position.x, crane > 0.5 ? 0 : h + 0.15, q.g.position.z).project(camera);
            lab.style.transform = `translate(${(proj.x * 0.5 + 0.5) * Wd}px, ${(-proj.y * 0.5 + 0.5) * Hd}px) translate(-50%, ${crane > 0.5 ? "22px" : "-100%"})`;
            lab.style.opacity = String(k * (hovered && hovered !== q.p ? 0.45 : 1));
            lab.dataset.wide = crane > 0.5 ? "1" : "";
          }
        });
        // formation lines between players in the same line, in screen space
        const svg = lines.current;
        if (svg) {
          svg.setAttribute("viewBox", `0 0 ${Wd} ${Hd}`);
          const pts = placed.map(({ x, z }) => { proj.set(x, 0, z).project(camera); return [(proj.x * 0.5 + 0.5) * Wd, (-proj.y * 0.5 + 0.5) * Hd]; });
          const byPos = {}; placed.forEach((q, i) => { (byPos[q.p.pos] ||= []).push(i); });
          let d = "";
          Object.values(byPos).forEach((ids) => {
            const sorted = [...ids].sort((a, b) => placed[a].z - placed[b].z);
            sorted.forEach((id, j) => { if (j) d += `M${pts[sorted[j - 1]][0].toFixed(1)},${pts[sorted[j - 1]][1].toFixed(1)}L${pts[id][0].toFixed(1)},${pts[id][1].toFixed(1)}`; });
          });
          const path = svg.firstChild; path.setAttribute("d", d); path.style.strokeDashoffset = String(1 - draw); path.style.opacity = String(draw);
        }
        if (total.current) total.current.textContent = (sum * span(p, 0.66, 0.9)).toFixed(1);
        flashes.forEach((f) => {
          f.userData.t -= dt;
          if (f.userData.t < 0) { const c = crowd[Math.floor(Math.random() * crowd.length)]; v.set(c.x, c.y + 0.02, c.z).applyMatrix4(c.g.matrixWorld); f.position.copy(v); f.userData.t = 1.5 + Math.random() * 4; f.userData.life = 0.18; }
          f.userData.life = Math.max(0, (f.userData.life || 0) - dt); f.material.opacity = f.userData.life > 0 ? 1 : 0;
        });
        el.style.cursor = hovered ? "pointer" : "default";
        const st = p < 0.22 ? 0 : p < 0.66 ? 1 : 2;
        setStep((s) => (s === st ? s : st));
        composer.render();
      }
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => { cancelAnimationFrame(raf); removeEventListener("resize", size); el.removeEventListener("pointermove", move); el.removeEventListener("click", click); renderer.dispose(); el.innerHTML = ""; };
  }, [placed]); // eslint-disable-line react-hooks/exhaustive-deps

  const steps = [
    null,
    [`A ${formation}, picked by the numbers.`, `The formation isn't chosen in advance: the model fills the eleven with the best predictions it can fit, one keeper, three to five defenders, two to five midfielders, one to three forwards.`],
    [`Predicted total: ${sum.toFixed(1)} points.`, `${cap.name} wears the armband (${cap.pred.toFixed(1)} predicted, counted twice). Click any player for his next five gameweeks.`],
  ];
  const onPick = (pl, input) => open(pl, input, `Ranked #${data.rank[pl.id]} of ${data.players.length} by predicted points.${pl.xi ? " In this week's best XI." : ""}`);
  return (
    <section ref={wrap} id="top" className="relative h-[360vh]">
      <div className="sticky top-0 h-screen overflow-hidden bg-bg">
        <div ref={mount} className="absolute inset-0" role="img"
          aria-label={`The model's best eleven for gameweek ${data.meta.gw} in a ${formation}: ${xi.map((p) => `${p.name} ${p.pred.toFixed(1)}`).join(", ")}. Captain ${cap.name}.`} />
        <svg ref={lines} className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden>
          <path fill="none" stroke="rgba(240,255,245,.55)" strokeWidth="1.5" strokeDasharray="1" pathLength="1" style={{ strokeDashoffset: 1 }} />
        </svg>
        <div className="pointer-events-none absolute inset-0" aria-hidden>
          {placed.map(({ p }, i) => (
            <div key={p.id} ref={(e) => (labels.current[i] = e)} className="group absolute left-0 top-0 whitespace-nowrap text-center transition-opacity duration-200" style={{ opacity: 0 }}>
              <div className="rounded-[3px] border border-white/10 bg-black/55 px-2 py-1 backdrop-blur-sm">
                <div className="text-[12px] font-medium leading-tight text-white">{p.name}{p.id === data.captain && <span className="ml-1 rounded-[2px] bg-[#ffd36b] px-1 text-[9px] font-semibold text-black">C</span>}</div>
                <div className="font-mono text-[10.5px] leading-tight" style={{ color: POS_HEX[p.pos] }}>{p.pred.toFixed(1)} <span className="text-white/45">{p.short}</span></div>
              </div>
            </div>
          ))}
        </div>
        <span ref={anchor} data-pop className="pointer-events-none absolute h-0 w-0" />
        <div className={`pointer-events-none absolute inset-0 transition-opacity duration-700 ${step === 0 ? "opacity-100" : "opacity-0"}`} aria-hidden>
          <div className="absolute inset-x-0 bottom-0 h-[46%] bg-gradient-to-t from-bg via-bg/55 to-transparent" />
        </div>
        <div className={`pointer-events-none absolute inset-y-0 left-0 w-[46%] bg-gradient-to-r from-bg/85 via-bg/50 to-transparent transition-opacity duration-700 max-lg:hidden ${step ? "opacity-100" : "opacity-0"}`} aria-hidden />

        {/* the title card, like the graphic before kick-off */}
        <div className={`page absolute inset-x-0 bottom-0 z-10 pb-10 transition-[opacity,transform] duration-700 lg:pb-14 ${step === 0 ? "" : "pointer-events-none translate-y-6 opacity-0"}`}>
          <h1 className="title-in font-display text-[clamp(64px,15.5vw,290px)] leading-[0.8]" aria-label={`Gameweek ${data.meta.gw}: the model's eleven`}>
            <span className="block">Gameweek {data.meta.gw}</span>
          </h1>
          <div className="title-in-late mt-6 grid gap-6 lg:grid-cols-[minmax(0,560px)_auto_minmax(0,380px)] lg:items-end lg:gap-10">
            <p className="text-[17px] leading-relaxed text-text2 max-sm:text-[15px]">
              Predicted FPL points for all {data.players.length} players, refreshed every six hours. These are the model's eleven for this week: each beam is as tall as the player's predicted points.
              {data.stale && <span className="text-amber"> Data runs through gameweek {data.meta.played}.</span>}
            </p>
            <div className="flex flex-wrap gap-3">
              <a href="./dashboard.html" className="flex h-11 items-center rounded-full bg-text px-5 text-[14px] font-semibold text-bg hover:bg-mint">Open the dashboard</a>
              <a href="./research.html" className="flex h-11 items-center rounded-full border border-text/25 px-5 text-[14px] font-medium text-text hover:border-text/60">Read the model report</a>
            </div>
            <div className="max-lg:hidden"><Finder data={data} onPick={onPick} /></div>
          </div>
        </div>

        <div className={`page pointer-events-none relative z-10 pt-24 transition-opacity duration-500 lg:pt-28 ${step ? "" : "opacity-0"}`}>
          {step > 0 && (
            <div className="max-w-[520px] rounded-[6px] max-lg:bg-bg/60 max-lg:p-4 max-lg:backdrop-blur">
              <div className="flex gap-1.5" aria-hidden>{steps.slice(1).map((_, i) => <i key={i} className={`h-[3px] w-8 rounded-full transition-colors duration-500 ${i + 1 <= step ? "bg-text" : "bg-line2"}`} />)}</div>
              <h2 key={step} className="mt-5 animate-[rise_.7s_cubic-bezier(.2,.7,.1,1)] font-display text-[clamp(44px,5.4vw,84px)] leading-[0.9]">{steps[step][0]}</h2>
              <p key={`b${step}`} className="mt-4 animate-[rise_.9s_cubic-bezier(.2,.7,.1,1)] text-[15px] leading-relaxed text-text2 max-sm:text-[14px]">{steps[step][1]}</p>
              <div className={`mt-8 transition-opacity duration-700 max-sm:mt-5 ${step === 2 ? "opacity-100" : "opacity-0"}`}>
                <div className="text-[13px] font-medium text-text3">Predicted, captain doubled</div>
                <div ref={total} className="num font-display text-[clamp(84px,9vw,150px)] leading-none text-mint">0.0</div>
                <a href="./dashboard.html#players" className="pointer-events-auto mt-3 inline-block text-[14px] font-medium text-text2 hover:text-text">See all {data.players.length} players</a>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
