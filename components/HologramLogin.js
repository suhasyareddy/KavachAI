"use client";

import { useEffect, useRef, useState } from "react";
import AppLoader from "@/components/AppLoader";

/**
 * HologramLogin — standalone (React + Canvas 2D, no other dependencies).
 * A particle storm assembles into a hologram bust. It holds still while you type,
 * any mistake or wrong login tears it red (until you edit a field), the right key snaps it solid green.
 */

const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const sm = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const h = (x) => { const s = Math.sin(x * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const COL = { idle: [53, 242, 160], fail: [255, 90, 110], ok: [170, 255, 90] }; // emerald -> red -> lime

function makeParticles(N) {
  const P = {};
  ["sa", "sr", "sh", "sw", "tx", "ty", "tz", "dl", "sz"].forEach((k) => (P[k] = new Float32Array(N)));
  for (let i = 0; i < N; i++) {
    const r = Math.random, k = r(), th = r() * TAU;
    let x, y, z;
    if (k < 0.26) { // head
      const ph = Math.acos(2 * r() - 1), R = 0.82 * (0.94 + r() * 0.1);
      x = R * Math.sin(ph) * Math.cos(th); y = 1.95 + R * Math.cos(ph); z = R * Math.sin(ph) * Math.sin(th) * 0.95;
    } else if (k < 0.32) { // neck
      x = 0.3 * Math.cos(th); z = 0.3 * Math.sin(th); y = 0.95 + r() * 0.35;
    } else if (k < 0.42) { // stand
      x = 0.5 * Math.cos(th); z = 0.5 * Math.sin(th); y = -1.15 + r() * 0.6;
    } else { // shoulders dome
      const c = r(), s = Math.sqrt(1 - c * c), sh = 0.92 + r() * 0.1;
      x = 1.9 * s * Math.cos(th) * sh; y = -0.55 + 1.5 * c * sh; z = 1.0 * s * Math.sin(th) * sh;
    }
    P.tx[i] = x; P.ty[i] = y; P.tz[i] = z;
    P.sa[i] = r() * TAU; P.sr[i] = 1.2 + r() * 3.6; P.sh[i] = -1.5 + r() * 5;
    P.sw[i] = (0.5 + r()) * (r() < 0.5 ? 1 : -1) * 0.8; P.dl[i] = r();
    P.sz[i] = r() < 0.06 ? 2.4 : 0.6 + r() * 0.8;
  }
  return P;
}

export default function HologramLogin({
  brand = "KAVACH",
  demo = null,
  demoOnlyNotice = "",
  onGuestContinue,
  validate,
  onSuccess,
  onForgot,
  onRequest,
}) {
  const rootRef = useRef(null), canvasRef = useRef(null), acRef = useRef(null), timers = useRef([]);
  const S = useRef({ mode: "idle", g: 0, pulse: 0, a: 0, fail: 0, solid: 0, warp: 0, leave: false, col: [...COL.idle], target: COL.idle }).current;
  const [op, setOp] = useState(""), [key, setKey] = useState("");
  const [show, setShow] = useState(false), [focus, setFocus] = useState(null);
  const [phase, setPhase] = useState("idle"); // idle | verify | fail | ok
  const [toast, setToast] = useState(""), [sound, setSound] = useState(true), [leaving, setLeaving] = useState(false);

  const beep = (f, d = 0.08, type = "sine", vol = 0.04, slide = 0) => {
    if (!sound) return;
    try {
      const c = acRef.current || (acRef.current = new (window.AudioContext || window.webkitAudioContext)());
      if (c.state === "suspended") c.resume();
      const o = c.createOscillator(), g = c.createGain(), n = c.currentTime;
      o.type = type; o.frequency.setValueAtTime(f, n);
      if (slide) o.frequency.exponentialRampToValueAtTime(f * slide, n + d);
      g.gain.setValueAtTime(vol, n); g.gain.exponentialRampToValueAtTime(0.0001, n + d);
      o.connect(g).connect(c.destination); o.start(); o.stop(n + d);
    } catch { /* audio blocked */ }
  };

  // Two-pulse security gate buzzer for invalid input / rejected credentials.
  const buzzer = () => {
    if (!sound) return;
    try {
      const c = acRef.current || (acRef.current = new (window.AudioContext || window.webkitAudioContext)());
      if (c.state === "suspended") c.resume();
      const now = c.currentTime;
      const playPulse = (start, dur) => {
        const o1 = c.createOscillator(), o2 = c.createOscillator();
        const filter = c.createBiquadFilter(), g = c.createGain();
        o1.type = "sawtooth"; o1.frequency.setValueAtTime(110, start);
        o2.type = "square"; o2.frequency.setValueAtTime(118, start);
        filter.type = "lowpass"; filter.frequency.setValueAtTime(720, start);
        g.gain.setValueAtTime(0.0001, start);
        g.gain.linearRampToValueAtTime(0.09, start + 0.015);
        g.gain.setValueAtTime(0.085, start + dur - 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
        o1.connect(filter); o2.connect(filter);
        filter.connect(g).connect(c.destination);
        o1.start(start); o2.start(start);
        o1.stop(start + dur); o2.stop(start + dur);
      };
      playPulse(now, 0.14);
      playPulse(now + 0.18, 0.26);
    } catch { /* audio blocked */ }
  };

  // Soft agreeing two-note bell chime when access is granted.
  const chimeBell = () => {
    if (!sound) return;
    try {
      const c = acRef.current || (acRef.current = new (window.AudioContext || window.webkitAudioContext)());
      if (c.state === "suspended") c.resume();
      const now = c.currentTime;
      const playTone = (freq, start, dur, peak) => {
        const fund = c.createOscillator(), over = c.createOscillator();
        const gFund = c.createGain(), gOver = c.createGain();
        fund.type = "sine"; fund.frequency.setValueAtTime(freq, start);
        over.type = "sine"; over.frequency.setValueAtTime(freq * 2, start);
        gFund.gain.setValueAtTime(0.0001, start);
        gFund.gain.linearRampToValueAtTime(peak, start + 0.02);
        gFund.gain.exponentialRampToValueAtTime(0.0001, start + dur);
        gOver.gain.setValueAtTime(0.0001, start);
        gOver.gain.linearRampToValueAtTime(peak * 0.24, start + 0.015);
        gOver.gain.exponentialRampToValueAtTime(0.0001, start + dur * 0.65);
        fund.connect(gFund).connect(c.destination);
        over.connect(gOver).connect(c.destination);
        fund.start(start); over.start(start);
        fund.stop(start + dur); over.stop(start + dur);
      };
      playTone(523.25, now, 0.55, 0.045);        // C5 warm bell strike
      playTone(659.25, now + 0.12, 0.85, 0.05);  // E5 soft agreeing resonance
    } catch { /* audio blocked */ }
  };
  const later = (fn, ms) => timers.current.push(setTimeout(fn, ms));
  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  useEffect(() => { S.mode = phase; }, [phase, S]);
  useEffect(() => { S.still = focus !== null; }, [focus, S]); // hold the bust still while a field is focused

  // Typing is calm: no glitch, no pulse. Editing after an error just clears the red state.
  const typed = (set) => (e) => {
    set(e.target.value);
    if (phase === "fail") { S.fail = 0; S.target = COL.idle; setPhase("idle"); setToast(""); }
  };

  // Mistake or wrong login: hologram tears, turns red and stays red until the user edits a field.
  const fail = (msg) => {
    setPhase("fail"); S.target = COL.fail; S.fail = 1; S.a = 0.35; buzzer();
    setToast(msg);
  };

  const submit = async (e) => {
    e.preventDefault();
    if (phase === "verify" || phase === "ok") return;
    if (!/^\S+@\S+\.\S+$/.test(op.trim())) return fail("Invalid operator ID. Use your registered email.");
    if (!key || key.length < 6) return fail("Access key must be at least 6 characters.");
    setPhase("verify"); beep(320, 0.25, "sine", 0.05, 2);
    await new Promise((r) => setTimeout(r, 1100));
    let ok = false;
    let errMsg = "Sign-in is currently disabled (demo preview only — no verified session auth).";
    try {
      if (validate) {
        const res = await validate(op, key);
        if (typeof res === "object" && res !== null) {
          ok = Boolean(res.ok);
          if (res.error) errMsg = res.error;
        } else {
          ok = Boolean(res);
        }
      } else {
        ok = false;
      }
    } catch { ok = false; }
    if (ok) {
      setPhase("ok"); S.target = COL.ok; S.g = 0; chimeBell();
      later(() => { S.leave = true; setLeaving(true); }, 1000);
      later(() => onSuccess && onSuccess({ operator: op }), 2000);
    } else fail(errMsg);
  };

  useEffect(() => {
    const root = rootRef.current, canvas = canvasRef.current, ctx = canvas.getContext("2d");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const N = window.innerWidth < 700 ? 1800 : 3200, P = makeParticles(N);
    const spr = document.createElement("canvas"); spr.width = spr.height = 64;
    const sx = spr.getContext("2d"), gr = sx.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.2, "rgba(255,255,255,.5)"); gr.addColorStop(1, "rgba(255,255,255,0)");
    sx.fillStyle = gr; sx.fillRect(0, 0, 64, 64);

    let W = 1, H = 1, dpr = 1, f = 1, cx = 0, cy = 0, raf, last = performance.now(), t = 0, mx = 0, my = 0, tx = 0, ty = 0, dist = 7.5, pitch = 0.22;
    let PX = 0, PY = 0, PZ = 0;
    const proj = (x, y, z, yaw = 0) => {
      y -= 0.8;
      const c = Math.cos(yaw), s = Math.sin(yaw), x1 = x * c + z * s, z1 = -x * s + z * c;
      const cp = Math.cos(pitch), sp = Math.sin(pitch), y2 = y * cp + z1 * sp, z2 = -y * sp + z1 * cp, zc = z2 + dist, k = f / zc;
      PX = cx + x1 * k; PY = cy - y2 * k; PZ = zc;
    };
    const resize = () => {
      const r = root.getBoundingClientRect(); W = r.width; H = r.height; dpr = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = W * dpr; canvas.height = H * dpr;
      const narrow = W < 820; f = Math.min(H * 0.95, narrow ? W * 0.95 : 9999); cx = narrow ? W / 2 : W * 0.34; cy = narrow ? H * 0.3 : H * 0.5;
    };
    const ro = new ResizeObserver(resize); ro.observe(root); resize();
    const onMove = (e) => { tx = (e.clientX / window.innerWidth - 0.5) * 2; ty = (e.clientY / window.innerHeight - 0.5) * 2; };
    window.addEventListener("pointermove", onMove);

    const ring = (r, y, tilt, rgb, a, w) => {
      for (const [lw, al] of [[w * 4, a * 0.12], [w * 1.8, a * 0.3], [w * 0.7, a]]) {
        ctx.beginPath();
        for (let j = 0; j <= 72; j++) {
          const q = (j / 72) * TAU, x = r * Math.cos(q), z = r * Math.sin(q);
          proj(x, y + z * tilt, z, mx * 0.1); j ? ctx.lineTo(PX, PY) : ctx.moveTo(PX, PY);
        }
        ctx.lineWidth = lw; ctx.strokeStyle = `rgba(${rgb},${al})`; ctx.stroke();
      }
    };

    const frame = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000); last = now; t += dt * (reduce ? 0.3 : 1);
      const k0 = S.still ? 0 : 1; // no parallax while a field is focused
      mx += (tx * k0 - mx) * (1 - Math.exp(-dt * 3)); my += (ty * k0 - my) * (1 - Math.exp(-dt * 3));
      S.spinT = (S.spinT || 0) + (S.still ? 0 : dt * 0.4 * (reduce ? 0.3 : 1)); // bust rotation pauses while typing
      S.a += ((S.mode === "fail" ? 0.6 : 1) - S.a) * (1 - Math.exp(-dt * (S.mode === "fail" ? 6 : 1.1)));
      S.g *= Math.exp(-dt * 5); S.pulse *= Math.exp(-dt * 3); S.fail *= Math.exp(-dt * 1.1);
      S.solid += ((S.mode === "ok" ? 1 : 0) - S.solid) * (1 - Math.exp(-dt * 6));
      const rate = S.mode === "ok" ? 14 : 7;
      for (let k = 0; k < 3; k++) S.col[k] += (S.target[k] - S.col[k]) * (1 - Math.exp(-dt * rate));
      if (S.leave) S.warp = Math.min(1, S.warp + dt * 1.1);
      dist = lerp(7.5, 2.5, sm(S.warp)); pitch = 0.22 + my * 0.06;
      const g = Math.max(S.g, S.fail * 0.9), rgb = S.col.map(Math.round).join(","), rgbW = S.col.map((v) => Math.round(lerp(v, 255, 0.6))).join(",");
      const fade = 1 - sm(S.warp) * 0.85, spin = S.spinT + mx * 0.3, scanY = -1 + ((t * 0.5) % 1) * 4.2;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = fade;

      // light cone
      proj(-1.9, -1.15, 0); const bl = [PX, PY]; proj(1.9, -1.15, 0); const br = [PX, PY];
      proj(0.9, 3.6, 0); const tr = [PX, PY]; proj(-0.9, 3.6, 0); const tl = [PX, PY];
      const cg = ctx.createLinearGradient(0, bl[1], 0, tl[1]);
      cg.addColorStop(0, `rgba(${rgb},${0.22 + S.solid * 0.15})`); cg.addColorStop(1, `rgba(${rgb},0)`);
      ctx.fillStyle = cg; ctx.beginPath(); ctx.moveTo(...bl); ctx.lineTo(...br); ctx.lineTo(...tr); ctx.lineTo(...tl); ctx.fill();

      // floor rings + ripples
      const base = 1 + S.pulse * 0.06;
      ring(2.0 * base, -1.15, 0, rgb, 0.9, 2.2); ring(1.45 * base, -1.15, 0, rgb, 0.5, 1.2);
      for (let k = 0; k < 3; k++) { const q = (t * 0.35 + k / 3) % 1; ring(0.8 + q * 2.8, -1.15, 0, rgb, (1 - q) * 0.4, 1); }

      // orbit rings + orbs
      const orb = [[3.9, 0.15, 0.5], [3.1, 0.95, -0.7], [2.5, 1.7, 0.9]];
      orb.forEach(([r, y, s], k) => {
        const tilt = 0.1 * Math.sin(t * 0.5 + k) + g * 0.12 * Math.sin(t * 40 + k);
        ring(r * (1 + S.pulse * 0.04), y, tilt, rgb, 0.55 + S.solid * 0.4, 1.4 + S.solid * 1.2);
        const q = t * s * 1.4 + k * 2.1, x = r * Math.cos(q), z = r * Math.sin(q);
        proj(x, y + z * tilt, z, mx * 0.1); const sz = (22 + S.pulse * 14) * (f / PZ / 90);
        ctx.drawImage(spr, PX - sz, PY - sz, sz * 2, sz * 2);
      });

      // head halo
      proj(0, 1.95, 0); const hr = f / PZ * 1.7, hg = ctx.createRadialGradient(PX, PY, 0, PX, PY, hr);
      hg.addColorStop(0, `rgba(${rgb},${0.18 + S.solid * 0.4})`); hg.addColorStop(1, `rgba(${rgb},0)`);
      ctx.fillStyle = hg; ctx.fillRect(PX - hr, PY - hr, hr * 2, hr * 2);

      // particles
      const fr = Math.floor(t * 25);
      for (let pass = 0; pass < 2; pass++) {
        ctx.fillStyle = pass ? `rgb(${rgbW})` : `rgb(${rgb})`;
        const s0 = pass ? Math.floor(N * 0.8) : 0, s1 = pass ? N : Math.floor(N * 0.8);
        for (let i = s0; i < s1; i++) {
          const ang = P.sa[i] + t * P.sw[i], sr = P.sr[i];
          const e = sm((S.a - P.dl[i] * 0.5) / 0.5);
          let x = lerp(sr * Math.cos(ang), P.tx[i], e), y = lerp(P.sh[i] + Math.sin(t * 0.8 + P.sa[i]) * 0.3, P.ty[i], e), z = lerp(sr * Math.sin(ang), P.tz[i], e);
          if (g > 0.02) {
            const band = Math.floor((y + 2) * 5) + fr;
            if (h(band * 1.7) > 1 - g * 0.6) x += (h(band) - 0.5) * g * 2.6;
            const j = h(i + fr * 7.3); x += (j - 0.5) * g * 0.25; z += (h(i * 3.1 + fr) - 0.5) * g * 0.25;
          }
          proj(x, y, z, spin);
          if (PZ < 0.3) continue;
          const scan = Math.exp(-((y - scanY) ** 2) * 40);
          ctx.globalAlpha = clamp(0.4 + scan * 0.6 + S.solid * 0.35 + S.pulse * 0.2 + e * 0.1, 0, 1) * fade;
          const px = clamp(P.sz[i] * (f / PZ) * 0.018 * (1 + S.solid * 0.5), 0.8, 5);
          if (P.sz[i] > 2) ctx.drawImage(spr, PX - px * 3, PY - px * 3, px * 6, px * 6); else ctx.fillRect(PX - px / 2, PY - px / 2, px, px);
        }
      }

      // tear bars
      if (g > 0.15) {
        ctx.globalAlpha = g * 0.5 * fade; ctx.fillStyle = `rgb(${rgb})`;
        for (let k = 0; k < 4; k++) if (h(k + fr) > 0.5) ctx.fillRect(cx - f * 0.3 + (h(k * 9 + fr) - 0.5) * f * 0.1, cy - f * 0.25 + h(k * 5 + fr) * f * 0.5, f * (0.1 + h(k + 3) * 0.35), 1.5);
      }
      ctx.globalAlpha = 1; raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); window.removeEventListener("pointermove", onMove); };
  }, [S]);

  const pct = phase === "ok" || phase === "fail" ? 100 : phase === "verify" ? 90
    : Math.round((0.5 * Math.min(1, op.length / 10) + 0.5 * Math.min(1, key.length / 8)) * 100);
  const status = phase === "ok" ? "ACCESS GRANTED" : phase === "fail" ? "ACCESS DENIED" : phase === "verify" ? "VERIFYING IDENTITY"
    : focus === "key" && key ? "READING ACCESS KEY" : focus === "op" && op ? "READING OPERATOR ID" : "AWAITING INPUT";
  const rgbVar = phase === "ok" ? "170,255,90" : phase === "fail" ? "255,90,110" : "53,242,160";
  const subject = phase === "ok" ? (op.split("@")[0] || "OPERATOR").toUpperCase() : phase === "fail" ? "REJECTED" : "UNKNOWN";
  const signal = phase === "ok" ? "LOCKED" : phase === "fail" ? "REJECTED" : "SCANNING";

  return (
    <section ref={rootRef} className={`hl ${leaving ? "leaving" : ""}`} style={{ "--c": rgbVar }} aria-label={`${brand} sign in`}>
      <style>{CSS}</style>
      <div className="hl-aur a1" /><div className="hl-aur a2" />
      <canvas ref={canvasRef} aria-hidden="true" />
      <div className="hl-top">
        <span className="hl-brand"><i />{brand}</span>
        <button className="hl-snd" onClick={() => setSound(!sound)} aria-pressed={sound} aria-label="Toggle sound">{sound ? "SND ON" : "SND OFF"}</button>
      </div>
      <pre className="hl-tele">{`SUBJECT  ${subject}\nSIGNAL   ${signal}\nCHANNEL  IDENTITY GATE`}</pre>

      <form className="hl-card" onSubmit={submit} autoComplete="off" noValidate>
        <div className="hl-stat" aria-live="polite"><span>{status}</span><span>{String(pct).padStart(2, "0")}%</span></div>
        <div className="hl-bar"><b style={{ width: `${pct}%` }} /></div>
        <small className="hl-gate">
          {demoOnlyNotice ? "DEMO PREVIEW ONLY • AUTH DISABLED" : "IDENTITY GATE"}
        </small>
        <h2>{demoOnlyNotice ? "Preview Login Gate" : "Identify yourself"}</h2>
        <p>
          {demoOnlyNotice ||
            "Step into the projector. Your hologram reads each key you enter."}
        </p>
        <label>OPERATOR ID
          <input value={op} onChange={typed(setOp)} onFocus={() => setFocus("op")} onBlur={() => setFocus(null)} placeholder="you@company.com" type="email" />
        </label>
        <label>ACCESS KEY
          <span className="hl-pw">
            <input value={key} onChange={typed(setKey)} onFocus={() => setFocus("key")} onBlur={() => setFocus(null)} placeholder="••••••••" type={show ? "text" : "password"} />
            <button type="button" onClick={() => setShow(!show)} aria-label={show ? "Hide key" : "Show key"}>{show ? "HIDE" : "SHOW"}</button>
          </span>
        </label>
        <button className={`hl-go ${phase}`} type="submit" disabled={phase === "verify" || phase === "ok"}>
          {phase === "verify" ? <><AppLoader variant="inline" scene="iris" label="Verifying identity" />Verifying</> : phase === "ok" ? "Access granted" : "Authenticate"}
        </button>
        {onGuestContinue && (
          <button
            type="button"
            className="hl-demo hl-demo-btn"
            onClick={onGuestContinue}
          >
            Continue to Scanner Without Login →
          </button>
        )}
        <div className="hl-links">
          <button type="button" onClick={onForgot}>Lost your key?</button>
          <button type="button" onClick={onRequest}>Request access</button>
        </div>
      </form>
      {toast && <div className="hl-toast" role="alert">{toast}</div>}
    </section>
  );
}

const CSS = `
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&family=JetBrains+Mono:wght@400;600&display=swap');
.hl{position:relative;width:100%;min-height:calc(100vh - 58px);overflow:hidden;background:radial-gradient(ellipse at 34% 55%,#04180e 0%,#010503 70%);color:#eafff3;font-family:'Outfit',system-ui,sans-serif;transition:opacity 1s ease}
.hl.leaving{opacity:0}
.hl *{box-sizing:border-box}
.hl canvas{position:absolute;inset:0;width:100%;height:100%}
.hl-aur{position:absolute;width:48vw;height:32vh;filter:blur(70px);opacity:.4;pointer-events:none;background:radial-gradient(closest-side,#2cff7a,transparent);animation:hl-drift 14s ease-in-out infinite alternate}
.hl-aur.a1{top:2%;left:-12%}
.hl-aur.a2{bottom:-6%;right:-10%;background:radial-gradient(closest-side,#9be34a,transparent);animation-delay:-6s}
@keyframes hl-drift{to{transform:translate3d(12vw,4vh,0) scale(1.25)}}
.hl-top{position:absolute;top:18px;left:22px;right:22px;display:flex;justify-content:space-between;font:600 .62rem 'JetBrains Mono',monospace;letter-spacing:.2em}
.hl-brand{display:flex;align-items:center;gap:8px;color:rgb(var(--c))}
.hl-brand i{width:12px;height:12px;border:1.5px solid rgb(var(--c));border-radius:50%;box-shadow:0 0 8px rgb(var(--c)),inset 0 0 4px rgb(var(--c))}
.hl-snd{background:none;border:0;color:rgba(var(--c),.7);font:inherit;cursor:pointer}
.hl-tele{position:absolute;left:22px;bottom:20px;margin:0;font:400 .58rem/1.7 'JetBrains Mono',monospace;letter-spacing:.14em;color:rgba(var(--c),.75)}
.hl-card{position:absolute;right:6vw;top:50%;transform:translateY(-50%);width:min(340px,90vw);padding:18px;border-radius:14px;
  border:1px solid rgba(var(--c),.4);background:linear-gradient(160deg,rgba(8,40,26,.6),rgba(3,16,10,.78));backdrop-filter:blur(14px);
  box-shadow:0 0 44px rgba(var(--c),.22),inset 0 0 22px rgba(var(--c),.08);transition:border-color .3s,box-shadow .3s}
.hl-stat{display:flex;justify-content:space-between;font:600 .56rem 'JetBrains Mono',monospace;letter-spacing:.18em;color:rgb(var(--c))}
.hl-bar{height:5px;margin:6px 0 14px;background:rgba(var(--c),.12);border-radius:2px;overflow:hidden}
.hl-bar b{display:block;height:100%;background:repeating-linear-gradient(90deg,rgb(var(--c)) 0 3px,transparent 3px 5px);transition:width .35s ease;filter:drop-shadow(0 0 4px rgb(var(--c)))}
.hl-gate{display:block;font:400 .52rem 'JetBrains Mono',monospace;letter-spacing:.2em;color:rgba(var(--c),.8)}
.hl h2{margin:4px 0 4px;font-weight:600;font-size:1.35rem}
.hl p{margin:0 0 14px;font-size:.76rem;font-weight:300;color:#9fd9bb;line-height:1.45}
.hl label{display:block;margin-bottom:11px;font:400 .52rem 'JetBrains Mono',monospace;letter-spacing:.18em;color:rgba(var(--c),.85)}
.hl input{display:block;width:100%;margin-top:5px;padding:10px 12px;border-radius:8px;border:1px solid rgba(var(--c),.25);background:rgba(255,255,255,.04);
  color:#eafff3;font:400 .85rem 'Outfit',sans-serif;outline:0;transition:border-color .2s,box-shadow .2s}
.hl input:focus{border-color:rgb(var(--c));box-shadow:0 0 0 3px rgba(var(--c),.18),0 0 16px rgba(var(--c),.3)}
.hl-pw{position:relative;display:block}
.hl-pw button{position:absolute;right:8px;top:50%;transform:translateY(-35%);background:none;border:0;color:rgba(var(--c),.8);font:600 .5rem 'JetBrains Mono',monospace;letter-spacing:.14em;cursor:pointer}
.hl-go{width:100%;margin-top:4px;padding:11px;border:0;border-radius:8px;cursor:pointer;font:600 .85rem 'Outfit',sans-serif;color:#02140a;
  background:linear-gradient(180deg,#b8ffd9,#35f2a0);box-shadow:0 0 22px rgba(53,242,160,.45);display:flex;align-items:center;justify-content:center;gap:8px;transition:background .3s,box-shadow .3s}
.hl-go.fail{background:linear-gradient(180deg,#ffb0ba,#ff5a6e);box-shadow:0 0 22px rgba(255,90,110,.5)}
.hl-go.ok{background:linear-gradient(180deg,#e2ffb0,#a6f04a);box-shadow:0 0 28px rgba(170,255,90,.6)}
.hl-go:disabled{cursor:default;opacity:.9}
.hl-demo{display:block;width:100%;margin-top:9px;text-align:center;font:400 .52rem 'JetBrains Mono',monospace;letter-spacing:.08em;color:#6fb996}
.hl-demo-btn{background:none;border:0;padding:4px 0;cursor:pointer;transition:color .2s}
.hl-demo-btn:hover{color:rgb(var(--c))}
.hl-links{display:flex;justify-content:space-between;margin-top:10px}
.hl-links button{background:none;border:0;padding:0;color:#6fb996;font:400 .66rem 'Outfit',sans-serif;cursor:pointer}
.hl-links button:hover{color:rgb(var(--c))}
.hl button:focus-visible{outline:2px solid rgb(var(--c));outline-offset:3px}
.hl-toast{position:absolute;left:50%;bottom:22px;transform:translateX(-50%);max-width:92vw;padding:8px 14px;border-radius:8px;border:1px solid rgba(255,90,110,.6);background:rgba(30,6,10,.8);
  color:#ffd0d6;font:400 .62rem 'JetBrains Mono',monospace;letter-spacing:.04em;animation:hl-in .25s ease}
@keyframes hl-in{from{opacity:0;transform:translate(-50%,8px)}}
@media (max-width:820px){.hl-card{right:auto;left:50%;top:auto;bottom:4vh;transform:translateX(-50%)}.hl-tele{display:none}.hl-toast{bottom:auto;top:56px}}
@media (prefers-reduced-motion:reduce){.hl-aur{animation:none}}
`;
