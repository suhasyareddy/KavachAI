"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import ProcessingUnit from "@/components/ProcessingUnit";
import { useLanguage } from "@/context/LanguageContext";

/**
 * CyberScrollExperience — standalone, dependency-free (React + Canvas 2D).
 * One particle system morphs across scroll: galaxy -> threat-map orbit -> warp -> wave terrain.
 * Note: no ancestor of this component may set `overflow: hidden` (the stage uses position: sticky).
 */

const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const sm = (x) => {
  x = clamp(x);
  return x * x * (3 - 2 * x);
};
const easeInOutCubic = (t) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const lerp = (a, b, t) => a + (b - a) * t;
const mod = (a, n) => ((a % n) + n) % n;
const h = (x) => {
  const s = Math.sin(x * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

const RGB_DARK = [
  [242, 255, 248],
  [184, 255, 217],
  [53, 242, 160],
  [166, 240, 74],
  [25, 201, 122],
  [93, 240, 208],
];
const RGB_LIGHT = [
  [15, 23, 42],
  [5, 150, 105],
  [16, 185, 129],
  [13, 148, 136],
  [4, 120, 87],
  [51, 65, 85],
];
const TR = [
  [0.08, 0.2],
  [0.36, 0.46],
  [0.52, 0.62],
];
const CAM = [
  { d: 14, p: 0.5 },
  { d: 15, p: 0.12 },
  { d: 5, p: 0 },
  { d: 3.2, p: 0.1 },
];
const EXP = [4, 2.5, 5];

const NODE_COORDS = [
  { key: 0 },
  { key: 1 },
  { key: 2 },
  { key: 3 },
  { key: 4 },
].map((n, i) => {
  const a = ((-90 + i * 72) * Math.PI) / 180;
  return { ...n, x: 50 + Math.cos(a) * 33, y: 50 + Math.sin(a) * 36, i };
});

const MENU_TARGETS = [0.27, 0.67, 0.8, 0.93];

function sceneAt(p) {
  for (let k = 0; k < 3; k++) {
    const [s, e] = TR[k];
    if (p < s) return [k, k, 0];
    if (p < e) return [k, k + 1, (p - s) / (e - s)];
  }
  return [3, 3, 0];
}

let X = 0,
  Y = 0,
  Z = 0;
function place(k, i, P, t, p) {
  const u = P.u[i],
    v = P.v[i],
    w = P.w[i];
  if (k === 0) {
    if (w > 0.9) {
      X = (u - 0.5) * 30;
      Z = (v - 0.5) * 30;
      Y = (h(i) - 0.5) * 10;
      const a = t * 0.02,
        c = Math.cos(a),
        s = Math.sin(a),
        x = X * c - Z * s;
      Z = X * s + Z * c;
      X = x;
      return;
    }
    const r = Math.pow(u, 0.65) * 6.4 + 0.15;
    const a =
      Math.floor(v * 4) * (TAU / 4) +
      r * 0.95 +
      (w / 0.9 - 0.5) * (0.55 + 0.14 * r) +
      t * (0.14 + 0.06 / (1 + r));
    X = r * Math.cos(a) + (h(i * 1.3) - 0.5) * (0.3 + 0.08 * r);
    Z = r * Math.sin(a) + (h(i * 1.7) - 0.5) * (0.3 + 0.08 * r);
    Y = (h(i * 2.1) - 0.5) * 0.5 * Math.exp(-0.25 * r);
  } else if (k === 1) {
    const th = u * TAU + t * 0.2,
      ph = Math.acos(2 * v - 1);
    const R =
      (1.3 + Math.pow(w, 0.8) * 3.9) * (1 + 0.03 * Math.sin(t * 1.3 + u * 20));
    X = R * Math.sin(ph) * Math.cos(th);
    Y = R * Math.cos(ph);
    Z = R * Math.sin(ph) * Math.sin(th);
  } else if (k === 2) {
    const a = u * TAU + t * 0.1,
      rad = 0.8 + Math.pow(v, 0.7) * 6.2;
    X = rad * Math.cos(a);
    Y = rad * Math.sin(a);
    Z = mod(w * 30 - t * 9 - p * 30, 30) - 5;
  } else {
    X = (u - 0.5) * 26;
    Z = mod(v * 26 - t * 1.2 - p * 40, 26) - 1.5;
    Y =
      -1.7 +
      0.6 * Math.sin(X * 0.45 + t * 0.9) * Math.cos(Z * 0.38 + t * 0.6) +
      0.35 * Math.sin(Z * 0.7 - t * 1.3 + X * 0.2) +
      0.25 * Math.sin(X * 1.1 + Z * 0.3 - t) +
      (w - 0.5) * 0.3;
  }
}

function makeParticles(N) {
  const f = () => Math.random();
  const P = { N };
  ["u", "v", "w", "dl", "ex", "ey", "ez", "sz", "ph"].forEach(
    (k) => (P[k] = new Float32Array(N))
  );
  for (let i = 0; i < N; i++) {
    P.u[i] = f();
    P.v[i] = f();
    P.w[i] = f();
    P.dl[i] = f();
    P.ph[i] = f() * TAU;
    const th = f() * TAU,
      z = f() * 2 - 1,
      r = Math.sqrt(1 - z * z);
    P.ex[i] = r * Math.cos(th);
    P.ey[i] = z;
    P.ez[i] = r * Math.sin(th);
    P.sz[i] = f() < 0.07 ? 2.2 + f() : 0.5 + f() * 0.9;
  }
  return P;
}

const Layer = ({ r, className = "", children }) => (
  <div className={`kv-l ${className}`} data-r={r.join(",")}>
    {children}
  </div>
);

function Hud({ arrestTypes }) {
  const cards = arrestTypes && arrestTypes.length
    ? arrestTypes
    : [
        {
          title: "1. Fake Police / CBI Video Call",
          desc: "Caller wears a fake uniform on video and claims your ID is in a crime case.",
        },
        {
          title: "2. Courier / Customs Parcel Scare",
          desc: "Caller says a parcel in your name has illegal items and tells you to stay silent.",
        },
        {
          title: "3. Fake 'Safe Account' Money Demand",
          desc: "Scammer asks you to transfer money for checking — real officers never ask for money.",
        },
      ];

  return (
    <div className="kv-hud" data-testid="arrest-types-hud">
      {cards.map((item, i) => (
        <div className="kv-card kv-card-info" key={i}>
          <span className="kv-card-title">{item.title}</span>
          <p className="kv-card-desc">{item.desc}</p>
        </div>
      ))}
    </div>
  );
}

function smoothScrollToY(targetY, duration = 900) {
  const startY = window.scrollY;
  const diff = targetY - startY;
  if (Math.abs(diff) < 2) return;
  const startTime = performance.now();

  const step = (now) => {
    const elapsed = clamp((now - startTime) / duration);
    const eased = easeInOutCubic(elapsed);
    window.scrollTo(0, startY + diff * eased);
    if (elapsed < 1) {
      requestAnimationFrame(step);
    }
  };
  requestAnimationFrame(step);
}

export default function CyberScrollExperience({
  brand = "KAVACH",
  tagline = "Awareness that stops scams before they reach you.",
  onDemo,
  onStart,
}) {
  const rootRef = useRef(null),
    stageRef = useRef(null),
    canvasRef = useRef(null);
  const railRef = useRef(null),
    pctRef = useRef(null),
    readyRef = useRef(false);
  const [pct, setPct] = useState(0);
  const [done, setDone] = useState(false);
  const [loaderMounted, setLoaderMounted] = useState(true);
  const [menu, setMenu] = useState(false);
  const { t } = useLanguage();
  const sh = t.scrollHero || {};
  const localizedNodes = (sh.nodes || []).length ? sh.nodes : [
    { t: "Check Links", s: "Spot fake payment & bill sites" },
    { t: "Fake Arrests", s: "Handle police/CBI video calls" },
    { t: "Unsafe Apps", s: "Check .apk files first" },
    { t: "Alert Family", s: "Warn relative in 1 tap" },
    { t: "Learn & Practice", s: "Simple drills for elders" },
  ];
  const localizedMenu = (sh.menu || []).length
    ? sh.menu
    : [
        ["5 Safety Tools", 0.27],
        ["How to Use App", 0.67],
        ["Steps & Guidelines", 0.8],
        ["App Safety Check", 0.93],
      ];

  const go = (q) => {
    const r = rootRef.current;
    if (!r) return;
    const top = r.getBoundingClientRect().top + window.scrollY;
    const targetY = top + q * (r.offsetHeight - window.innerHeight);
    smoothScrollToY(targetY, 1050);
    setMenu(false);
  };

  // Smooth loader backed by ProcessingUnit with clean post-fade unmount
  useEffect(() => {
    let raf, to, unmountTimer;
    const start = performance.now();
    const tick = (n) => {
      const k = clamp((n - start) / 1000);
      setPct(Math.round(sm(k) * 100));
      if (k < 1) raf = requestAnimationFrame(tick);
      else
        to = setTimeout(() => {
          readyRef.current = true;
          setDone(true);
          unmountTimer = setTimeout(() => setLoaderMounted(false), 850);
        }, 180);
    };
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      clearTimeout(to);
      clearTimeout(unmountTimer);
    };
  }, []);

  // Smooth particle engine
  useEffect(() => {
    const root = rootRef.current,
      stage = stageRef.current,
      canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const reduce = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    const N = window.innerWidth < 700 ? 3200 : 6500;
    const P = makeParticles(N),
      NB = RGB_DARK.length,
      per = Math.ceil(N / NB);
    const buildSprites = (palette) =>
      palette.map(([r, g, b]) => {
        const c = document.createElement("canvas");
        c.width = c.height = 64;
        const x = c.getContext("2d"),
          gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
        gr.addColorStop(0, `rgba(${r},${g},${b},1)`);
        gr.addColorStop(0.18, `rgba(${r},${g},${b},.55)`);
        gr.addColorStop(1, `rgba(${r},${g},${b},0)`);
        x.fillStyle = gr;
        x.fillRect(0, 0, 64, 64);
        return c;
      });
    const COL_DARK = RGB_DARK.map(([r, g, b]) => `rgb(${r},${g},${b})`);
    const COL_LIGHT = RGB_LIGHT.map(([r, g, b]) => `rgb(${r},${g},${b})`);
    const SPR_DARK = buildSprites(RGB_DARK);
    const SPR_LIGHT = buildSprites(RGB_LIGHT);
    const layers = [...root.querySelectorAll("[data-r]")].map((el) => ({
      el,
      r: el.dataset.r.split(",").map(Number),
    }));

    let W = 1,
      H = 1,
      dpr = 1,
      f = 1,
      cx = 0,
      cy = 0,
      raf,
      last = performance.now();
    let t = 0,
      cur = 0,
      mx = 0,
      my = 0,
      tx = 0,
      ty = 0,
      intro = 0;

    const resize = () => {
      const r = stage.getBoundingClientRect();
      W = r.width;
      H = r.height;
      dpr = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = W * dpr;
      canvas.height = H * dpr;
      f = Math.max(Math.min(W, H * 1.5) * 0.75, H * 0.5);
      cx = W / 2;
      cy = H * 0.52;
    };
    const ro = new ResizeObserver(resize);
    ro.observe(stage);
    resize();
    const onMove = (e) => {
      tx = (e.clientX / window.innerWidth - 0.5) * 2;
      ty = (e.clientY / window.innerHeight - 0.5) * 2;
    };
    window.addEventListener("pointermove", onMove);

    const frame = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      t += dt * (reduce ? 0.2 : 1);
      const rect = root.getBoundingClientRect();
      const target = clamp(
        -rect.top / Math.max(1, rect.height - window.innerHeight)
      );
      // Silky exponential damping for scroll interpolation
      cur += (target - cur) * (1 - Math.exp(-dt * 6.5));
      const p = cur;
      if (readyRef.current) intro = Math.min(1, intro + dt * 0.9);
      mx += (tx - mx) * (1 - Math.exp(-dt * 3.5));
      my += (ty - my) * (1 - Math.exp(-dt * 3.5));

      const [A, B, F] = sceneAt(p),
        ef = sm(F);
      const pitch = lerp(CAM[A].p, CAM[B].p, ef) + my * 0.08;
      const dist = lerp(CAM[A].d, CAM[B].d, ef);
      const yaw = mx * 0.3;
      const wT = (A === 2 ? 1 - ef : 0) + (B === 2 && A !== 2 ? ef : 0);
      const cp = Math.cos(pitch),
        sp = Math.sin(pitch),
        cyw = Math.cos(yaw),
        syw = Math.sin(yaw);

      const isDark = document.documentElement.classList.contains("dark");
      const COL = isDark ? COL_DARK : COL_LIGHT;
      const SPR = isDark ? SPR_DARK : SPR_LIGHT;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.globalCompositeOperation = "source-over";
      ctx.clearRect(0, 0, W, H);
      ctx.globalCompositeOperation = isDark ? "lighter" : "source-over";

      for (let b = 0; b < NB; b++) {
        ctx.fillStyle = COL[b];
        ctx.strokeStyle = COL[b];
        if (wT > 0.04) ctx.beginPath();
        const end = Math.min(N, (b + 1) * per);
        for (let i = b * per; i < end; i++) {
          place(A, i, P, t, p);
          let x = X,
            y = Y,
            z = Z;
          if (F > 0) {
            place(B, i, P, t, p);
            const e = sm((F - P.dl[i] * 0.5) / 0.5),
              s = Math.sin(Math.PI * e) * EXP[A];
            x = lerp(x, X, e) + P.ex[i] * s;
            y = lerp(y, Y, e) + P.ey[i] * s;
            z = lerp(z, Z, e) + P.ez[i] * s;
          }
          const x1 = x * cyw + z * syw,
            z1 = -x * syw + z * cyw;
          const y2 = y * cp + z1 * sp,
            z2 = -y * sp + z1 * cp;
          const zc = z2 + dist;
          if (zc < 0.25) continue;
          const sc = f / zc,
            px0 = cx + x1 * sc,
            py0 = cy - y2 * sc;
          if (px0 < -30 || px0 > W + 30 || py0 < -30 || py0 > H + 30) continue;
          const px = clamp(P.sz[i] * sc * 0.03, 0.7, 7);
          ctx.globalAlpha =
            clamp(1.3 - zc * 0.045, 0.15, 1) *
            (0.7 + 0.3 * Math.sin(t * 2 + P.ph[i])) *
            intro;
          if (P.sz[i] > 2)
            ctx.drawImage(SPR[b], px0 - px * 3, py0 - px * 3, px * 6, px * 6);
          else ctx.fillRect(px0 - px / 2, py0 - px / 2, px, px);
          if (wT > 0.04) {
            const sc2 = f / (zc + wT * 2.6);
            ctx.moveTo(px0, py0);
            ctx.lineTo(cx + x1 * sc2, cy - y2 * sc2);
          }
        }
        if (wT > 0.04) {
          ctx.lineWidth = 1.1;
          ctx.globalAlpha = 0.5 * intro;
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;

      for (const {
        el,
        r: [a, b, c, d],
      } of layers) {
        const inn = sm((p - a) / (b - a)),
          out = sm((p - c) / (d - c)),
          o = inn * (1 - out);
        el.style.opacity = o;
        el.style.visibility = o < 0.01 ? "hidden" : "visible";
        el.style.pointerEvents = o > 0.5 ? "auto" : "none";
        el.style.transform = `translate3d(0,${(1 - inn) * 28 - out * 28}px,0)`;
        el.style.filter = o < 0.99 ? `blur(${(1 - inn + out) * 5}px)` : "none";
      }
      if (railRef.current) railRef.current.style.height = `${p * 100}%`;
      if (pctRef.current)
        pctRef.current.textContent = `${String(Math.round(p * 100)).padStart(
          3,
          "0"
        )}%`;
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      window.removeEventListener("pointermove", onMove);
    };
  }, []);

  return (
    <section
      className="kv"
      ref={rootRef}
      aria-label={`${brand} scroll experience`}
    >
      <style>{CSS}</style>
      <div className="kv-stage" ref={stageRef}>
        <div className="kv-aur a1" />
        <div className="kv-aur a2" />
        <canvas ref={canvasRef} aria-hidden="true" />
        <div className="kv-vig" />

        {/* Floating Chapters + Live Demo strip cleanly positioned below global fixed Navbar */}
        <div className="kv-subnav">
          <Layer r={[0.06, 0.12, 5, 6]} className="kv-menuwrap">
            <button
              type="button"
              className="kv-link"
              onClick={() => setMenu(!menu)}
              aria-expanded={menu}
            >
              {sh.chaptersLabel || "Quick Guide ▾"}
            </button>
            <ul className={`kv-menu ${menu ? "open" : ""}`}>
              {localizedMenu.map(([l, q], idx) => (
                <li key={idx}>
                  <button
                    type="button"
                    onClick={() => go(typeof q === "number" ? q : MENU_TARGETS[idx])}
                  >
                    {l}
                  </button>
                </li>
              ))}
            </ul>
          </Layer>
          <button type="button" className="kv-pill" onClick={onDemo}>
            {sh.openScanner || "Open Scanner +"}
          </button>
        </div>

        {/* Hero */}
        <Layer r={[-1, -0.5, 0.05, 0.12]} className="kv-hero">
          <h1>{brand}</h1>
          <p>{tagline}</p>
          <p className="kv-short-desc" data-testid="hero-short-app-desc">
            {sh.shortAppDesc}
          </p>
        </Layer>
        <Layer r={[-1, -0.5, 0.05, 0.12]} className="kv-herob">
          <div className="kv-herobtns">
            <button
              type="button"
              className="kv-pill big"
              onClick={() => go(0.27)}
            >
              {sh.beginBriefing || "See how it works +"}
            </button>
            <button
              type="button"
              className="kv-pill big secondary"
              onClick={onStart}
            >
              {sh.startScan || "Check a message now ↓"}
            </button>
          </div>
          <span className="kv-scroll">
            {sh.scrollToEnter || "Scroll down to learn more"}
          </span>
        </Layer>

        {/* Threat map */}
        <Layer r={[0.12, 0.2, 0.33, 0.39]} className="kv-maptitle">
          <h2>{sh.mapTitle || `Five simple ways ${brand} keeps you safe`}</h2>
        </Layer>
        {NODE_COORDS.map((n, idx) => {
          const item = localizedNodes[idx] || localizedNodes[0];
          return (
            <div
              className="kv-node"
              key={n.key}
              style={{
                left: `${n.x}%`,
                top: `${n.y}%`,
                animationDelay: `${-n.i * 1.1}s`,
              }}
            >
              <Layer r={[0.16 + n.i * 0.01, 0.24 + n.i * 0.01, 0.33, 0.39]}>
                <i className="kv-dot" />
                <strong>{item.t}</strong>
                <small>{item.s}</small>
              </Layer>
            </div>
          );
        })}

        {/* Warp */}
        <Layer r={[0.43, 0.47, 0.52, 0.56]} className="kv-warp">
          {sh.warpText || "Loading easy scam guide"}
        </Layer>

        {/* Chapters */}
        <div className="kv-chw">
          <Layer r={[0.62, 0.66, 0.74, 0.78]} className="kv-ch">
            <em>{sh.chapter1?.eyebrow || "How to Use This App"}</em>
            <h2>
              {sh.chapter1?.title || "Simple steps to check any suspicious message"}
            </h2>
            <p>
              {sh.chapter1?.body ||
                "Copy and paste any SMS or WhatsApp text, or upload a screenshot or call recording. Tap Analyze Now and hear calm voice advice."}
            </p>
          </Layer>
        </div>
        <div className="kv-chw right">
          <Layer r={[0.76, 0.8, 0.86, 0.9]} className="kv-ch">
            <em>{sh.chapter2?.eyebrow || "Steps & Guidelines"}</em>
            <h2>
              {sh.chapter2?.title || "Easy guide for elders and first-time users"}
            </h2>
            <p>
              {sh.chapter2?.body ||
                "Open our plain-language step-by-step guide to see how to use every safety tool easily."}
            </p>
            <Link
              href="/about"
              data-testid="hero-steps-guidelines-btn"
              className="kv-pill big inline-block no-underline"
            >
              {sh.chapter2?.buttonLabel || "Steps & Guidelines to Use This App"}
            </Link>
          </Layer>
        </div>
        <div className="kv-chw">
          <Layer r={[0.88, 0.92, 2, 3]} className="kv-ch">
            <em>{sh.chapter3?.eyebrow || "App Safety Check"}</em>
            <h2>
              {sh.chapter3?.title || "Check an app before you install it"}
            </h2>
            <p>
              {sh.chapter3?.body ||
                "Never install .apk files sent on WhatsApp. Check any app name or file here first."}
            </p>
            <button type="button" className="kv-pill big" onClick={onStart}>
              {sh.chapter3?.buttonLabel || "Start a free scan +"}
            </button>
          </Layer>
        </div>

        <Layer r={[0.66, 0.7, 0.86, 0.9]} className="kv-hudw">
          <Hud arrestTypes={sh.arrestTypes} />
        </Layer>

        <div className="kv-rail">
          <div ref={railRef} />
        </div>
        <span className="kv-pct" ref={pctRef}>
          000%
        </span>

        {loaderMounted && (
          <div className={`kv-load ${done ? "off" : ""}`} aria-hidden={done}>
            <ProcessingUnit
              progress={pct}
              label="Initializing KavachAI"
              style={{ minHeight: 0 }}
            />
            <span className="kv-lp kv-lp-badge">SYNCING {pct}%</span>
          </div>
        )}
      </div>
    </section>
  );
}

const CSS = `
.kv{position:relative;height:760vh;background:#020617;color:#f1f5f9;font-family:'Outfit',system-ui,sans-serif;transition:background-color .3s ease,color .3s ease}
html:not(.dark) .kv{background:#f8fafc;color:#0f172a}
.kv *{box-sizing:border-box}
.kv-stage{position:sticky;top:0;height:100vh;overflow:hidden}
.kv canvas{position:absolute;inset:0;width:100%;height:100%}
.kv-aur{position:absolute;width:48vw;height:32vh;filter:blur(75px);opacity:.48;pointer-events:none;
  background:radial-gradient(closest-side,#2cff7a,transparent);animation:kv-drift 14s ease-in-out infinite alternate}
html:not(.dark) .kv-aur{opacity:.16}
.kv-aur.a1{top:4%;left:-12%}
.kv-aur.a2{bottom:-6%;right:-10%;background:radial-gradient(closest-side,#9be34a,transparent);animation-delay:-6s}
@keyframes kv-drift{to{transform:translate3d(12vw,4vh,0) scale(1.25)}}
.kv-vig{position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(ellipse at center,transparent 50%,#020617 105%),
  repeating-linear-gradient(0deg,rgba(120,255,190,.025) 0 1px,transparent 1px 3px)}
html:not(.dark) .kv-vig{background:radial-gradient(ellipse at center,transparent 55%,rgba(241,245,249,.9) 105%)}
.kv-l{opacity:0;visibility:hidden;pointer-events:none;will-change:transform,opacity,filter}
.kv-subnav{position:absolute;top:76px;left:4vw;right:4vw;z-index:6;display:flex;align-items:flex-start;justify-content:space-between;pointer-events:none}
.kv-subnav > *{pointer-events:auto}
.kv-menuwrap{position:relative}
.kv-link{background:rgba(15,23,42,.72);backdrop-filter:blur(10px);border:1px solid rgba(52,211,153,.32);border-radius:999px;color:#f1f5f9;font:600 .7rem 'Outfit',sans-serif;letter-spacing:.1em;text-transform:uppercase;cursor:pointer;padding:7px 14px;transition:all .3s cubic-bezier(.22,1,.36,1)}
html:not(.dark) .kv-link{background:rgba(255,255,255,.92);border-color:#cbd5e1;color:#0f172a}
.kv-link:hover{border-color:#35f2a0;box-shadow:0 0 18px rgba(53,242,160,.35)}
.kv-menu{list-style:none;margin:8px 0 0;padding:6px;border:1px solid rgba(52,211,153,.28);border-radius:14px;background:rgba(15,23,42,.92);backdrop-filter:blur(12px);
  opacity:0;transform:translateY(-8px) scale(.97);pointer-events:none;transition:opacity .28s cubic-bezier(.22,1,.36,1),transform .28s cubic-bezier(.22,1,.36,1)}
html:not(.dark) .kv-menu{background:rgba(255,255,255,.98);border-color:#cbd5e1}
.kv-menu.open{opacity:1;transform:translateY(0) scale(1);pointer-events:auto}
.kv-menu button{display:block;width:100%;text-align:left;background:none;border:0;color:#e2e8f0;font:400 .85rem 'Outfit',sans-serif;padding:8px 14px;border-radius:8px;cursor:pointer;white-space:nowrap;transition:background .2s ease,color .2s ease}
html:not(.dark) .kv-menu button{color:#1e293b}
.kv-menu button:hover{background:rgba(53,242,160,.14);color:#f8fafc}
html:not(.dark) .kv-menu button:hover{background:#ecfdf5;color:#065f46}
.kv-pill{border:1px solid rgba(52,211,153,.55);background:rgba(15,23,42,.72);backdrop-filter:blur(10px);color:#f8fafc;border-radius:999px;
  padding:.58rem 1.15rem;font:600 .68rem 'Outfit',sans-serif;letter-spacing:.12em;text-transform:uppercase;cursor:pointer;
  transition:transform .3s cubic-bezier(.22,1,.36,1),box-shadow .3s cubic-bezier(.22,1,.36,1),border-color .3s ease,background .3s ease}
html:not(.dark) .kv-pill{background:#059669;border-color:#047857;color:#ffffff}
html:not(.dark) .kv-pill:hover{background:#047857;box-shadow:0 4px 14px rgba(5,150,105,.28)}
.kv-pill:hover{transform:translateY(-2px);box-shadow:0 0 24px rgba(53,242,160,.55);border-color:#35f2a0;background:rgba(53,242,160,.14)}
.kv-pill:active{transform:translateY(1px)}
.kv-pill.big{padding:.85rem 1.6rem;font-size:.74rem}
.kv-pill.secondary{border-color:rgba(148,163,184,.4);color:#e2e8f0}
html:not(.dark) .kv-pill.secondary{background:#ffffff;border-color:#cbd5e1;color:#0f172a}
html:not(.dark) .kv-pill.secondary:hover{background:#f1f5f9;border-color:#059669}
.kv button:focus-visible{outline:2px solid #10b981;outline-offset:3px}
.kv-hero{position:absolute;left:0;right:0;top:19vh;text-align:center;padding:0 5vw}
.kv-hero h1{margin:0;font-weight:600;font-size:clamp(3.2rem,10vw,8.2rem);letter-spacing:.05em;line-height:1;
  text-shadow:0 0 30px rgba(53,242,160,.55),0 0 80px rgba(53,242,160,.25)}
html:not(.dark) .kv-hero h1{text-shadow:0 2px 24px rgba(16,185,129,.18);color:#0f172a}
.kv-hero p{margin:16px auto 0;max-width:38ch;font-weight:400;font-size:clamp(.95rem,1.6vw,1.25rem);color:#cbd5e1}
html:not(.dark) .kv-hero p{color:#334155}
.kv-hero .kv-short-desc{margin:12px auto 0;max-width:48ch;font-size:clamp(.82rem,1.25vw,1rem);line-height:1.5;color:#94a3b8}
html:not(.dark) .kv-hero .kv-short-desc{color:#475569}
.kv-herob{position:absolute;left:0;right:0;bottom:7vh;display:flex;flex-direction:column;align-items:center;gap:16px}
.kv-herobtns{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;padding:0 4vw}
.kv-scroll{font-size:.6rem;letter-spacing:.3em;text-transform:uppercase;color:#94a3b8;position:relative;padding-bottom:26px}
html:not(.dark) .kv-scroll{color:#475569}
.kv-scroll::after{content:"";position:absolute;left:50%;bottom:0;width:1px;height:20px;background:linear-gradient(#10b981,transparent);animation:kv-s 1.6s ease-in-out infinite}
@keyframes kv-s{0%{transform:scaleY(0);transform-origin:top}50%{transform:scaleY(1);transform-origin:top}51%{transform-origin:bottom}100%{transform:scaleY(0);transform-origin:bottom}}
.kv-maptitle{position:absolute;left:0;right:0;top:15vh;text-align:center;padding:0 6vw}
.kv-maptitle h2{margin:0 auto;max-width:20ch;font-weight:600;font-size:clamp(1.4rem,3vw,2.4rem);text-shadow:0 0 24px #020617}
html:not(.dark) .kv-maptitle h2{text-shadow:0 2px 12px rgba(248,250,252,.95);color:#0f172a}
.kv-node{position:absolute;transform:translate(-50%,-50%);text-align:center;animation:kv-float 6s ease-in-out infinite;width:max-content;max-width:38vw}
@keyframes kv-float{50%{transform:translate(-50%,calc(-50% - 9px))}}
.kv-node strong{display:block;font-weight:600;font-size:clamp(.85rem,1.6vw,1.25rem);letter-spacing:.06em;text-shadow:0 0 18px #020617,0 0 10px rgba(53,242,160,.5)}
html:not(.dark) .kv-node strong{text-shadow:0 2px 12px rgba(248,250,252,.95);color:#0f172a}
.kv-node small{display:block;font-size:clamp(.62rem,1vw,.8rem);color:#94a3b8;margin-top:2px}
html:not(.dark) .kv-node small{color:#334155}
.kv-dot{display:block;width:8px;height:8px;border-radius:50%;margin:0 auto 8px;background:#10b981;box-shadow:0 0 0 0 rgba(16,185,129,.6);animation:kv-pulse 2s infinite}
@keyframes kv-pulse{to{box-shadow:0 0 0 14px rgba(16,185,129,0)}}
.kv-warp{position:absolute;left:0;right:0;top:50%;text-align:center;font-size:.72rem;letter-spacing:.35em;text-transform:uppercase;color:#a7f3d0;text-shadow:0 0 16px #35f2a0}
html:not(.dark) .kv-warp{color:#065f46;text-shadow:none}
.kv-chw{position:absolute;inset:0;display:flex;align-items:center;padding:0 7vw;pointer-events:none}
.kv-chw.right{justify-content:flex-end;text-align:right}
.kv-ch{max-width:min(520px,86vw);text-shadow:0 0 26px #020617,0 0 10px #020617}
html:not(.dark) .kv-ch{text-shadow:0 2px 14px rgba(248,250,252,.96)}
.kv-ch em{font-style:normal;font-size:.72rem;letter-spacing:.2em;text-transform:uppercase;color:#35f2a0}
html:not(.dark) .kv-ch em{color:#059669}
.kv-ch h2{margin:10px 0 14px;font-weight:600;font-size:clamp(1.9rem,4.8vw,3.9rem);line-height:1.05}
.kv-ch p{margin:0 0 22px;font-weight:400;font-size:clamp(.95rem,1.4vw,1.1rem);line-height:1.6;color:#cbd5e1;max-width:40ch}
html:not(.dark) .kv-ch p{color:#334155}
.kv-chw.right .kv-ch p{margin-left:auto}
.kv-hudw{position:absolute;left:0;right:0;bottom:6vh}
.kv-hud{display:flex;justify-content:center;gap:14px;padding:0 4vw;flex-wrap:wrap}
.kv-card{min-width:150px;padding:12px 16px;border:1px solid rgba(52,211,153,.28);border-radius:14px;background:rgba(15,23,42,.72);backdrop-filter:blur(10px);transition:border-color .3s ease}
html:not(.dark) .kv-card{background:rgba(255,255,255,.94);border-color:#cbd5e1;box-shadow:0 2px 10px rgba(15,23,42,.06)}
.kv-card-info{max-width:270px;flex:1 1 200px}
.kv-card-title{display:block;font-size:.78rem;font-weight:700;color:#35f2a0;margin-bottom:4px}
html:not(.dark) .kv-card-title{color:#059669}
.kv-card-desc{margin:0;font-size:.76rem;line-height:1.42;color:#e2e8f0}
html:not(.dark) .kv-card-desc{color:#1e293b}
.kv-card-l{display:block;font-size:.68rem;color:#94a3b8;margin-bottom:2px}
html:not(.dark) .kv-card-l{color:#475569}
.kv-card b{display:block;font-size:1.5rem;font-weight:600;font-variant-numeric:tabular-nums;text-shadow:0 0 14px rgba(53,242,160,.6)}
html:not(.dark) .kv-card b{text-shadow:none;color:#0f172a}
.kv-card svg{display:block;width:100%;height:18px;margin-top:6px}
.kv-spark{fill:none;stroke:#10b981;stroke-width:1.5;stroke-dasharray:140;animation:kv-dash 3.2s linear infinite;filter:drop-shadow(0 0 3px #10b981)}
@keyframes kv-dash{from{stroke-dashoffset:140}to{stroke-dashoffset:-140}}
.kv-rail{position:absolute;right:22px;top:50%;height:30vh;width:2px;transform:translateY(-50%);background:rgba(148,163,184,.25)}
.kv-rail div{width:100%;background:#10b981;box-shadow:0 0 10px #10b981;transition:height .12s linear}
.kv-pct{position:absolute;left:4vw;bottom:22px;font-size:.65rem;letter-spacing:.25em;color:#64748b;font-variant-numeric:tabular-nums}
.kv-load{position:absolute;inset:0;z-index:20;background:#020617;display:grid;place-items:center;transition:opacity .85s cubic-bezier(.22,1,.36,1)}
html:not(.dark) .kv-load{background:#f8fafc}
.kv-load.off{opacity:0;pointer-events:none}
.kv-lp-badge{position:absolute;bottom:8vh;left:50%;transform:translateX(-50%);padding:6px 14px;border-radius:999px;border:1px solid rgba(16,185,129,.35);background:rgba(2,6,23,.85);font-size:.7rem;font-weight:600;letter-spacing:.2em;color:#f1f5f9;pointer-events:none}
html:not(.dark) .kv-lp-badge{background:rgba(255,255,255,.92);color:#0f172a;border-color:#cbd5e1}
@media (max-width:700px){.kv-menuwrap{display:none}.kv-rail{right:10px}.kv-card{min-width:0;flex:1 1 90px;padding:10px}.kv-card b{font-size:1.15rem}}
@media (prefers-reduced-motion:reduce){.kv-aur,.kv-node,.kv-dot,.kv-spark,.kv-scroll::after{animation:none}}
`;
