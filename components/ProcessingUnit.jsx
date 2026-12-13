"use client";

import { useEffect, useRef } from "react";

/**
 * ProcessingUnit — standalone (React + Canvas 2D, no dependencies).
 * Recreates the "SYNC [update]" reel: red dotted tick rings, a sweeping laser beam,
 * teal / white spectrum fans, dot-matrix glyph glitches, white warp streaks,
 * the red iris burst and the thick bar rings. It loops a 26 s timeline by itself.
 *
 * <ProcessingUnit />                           // full auto loop
 * <ProcessingUnit scene="iris" />              // lock one look: scan | glitch | warp | iris | bars
 * <ProcessingUnit progress={62} />             // optional: teal bar ring fills to 62%
 * Give the parent an explicit height (the component fills it).
 */

const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const sm = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const bump = (x, a, b, c, d) => sm((x - a) / (b - a)) * (1 - sm((x - c) / (d - c)));
const h = (x) => { const s = Math.sin(x * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const RED = "255,45,55", HOT = "255,190,90", TEAL = "46,245,190", WHITE = "235,250,255";
const WORDS = ["SYNC", "ELF", "018", "FLAT", "CA35", "LANE", "T108"];
const FONT = { // 5x7 dot-matrix, one int per row
  E: [31, 16, 16, 30, 16, 16, 31], L: [16, 16, 16, 16, 16, 16, 31], F: [31, 16, 16, 30, 16, 16, 16],
  A: [14, 17, 17, 31, 17, 17, 17], T: [31, 4, 4, 4, 4, 4, 4], S: [15, 16, 16, 14, 1, 1, 30],
  Y: [17, 17, 10, 4, 4, 4, 4], N: [17, 25, 21, 19, 17, 17, 17], C: [14, 17, 16, 16, 16, 17, 14],
  1: [4, 12, 4, 4, 4, 4, 14], 0: [14, 17, 19, 21, 25, 17, 14], 8: [14, 17, 17, 14, 17, 17, 14],
  3: [30, 1, 1, 14, 1, 1, 30], 5: [31, 16, 30, 1, 1, 17, 14],
};

export default function ProcessingUnit({ scene = "auto", speed = 1, progress, className, style, label = "Processing" }) {
  const ref = useRef(null);
  const cfg = useRef({});
  cfg.current = { scene, speed, progress };

  useEffect(() => {
    const canvas = ref.current, ctx = canvas.getContext("2d");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let W = 1, H = 1, dpr = 1, R = 1, cx = 0, cy = 0, raf, last = performance.now(), t = 0, visible = true;
    const w = { g: 0, w: 0, i: 0, b: 0 };

    const resize = () => {
      const r = canvas.getBoundingClientRect(); W = r.width; H = r.height; dpr = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = W * dpr; canvas.height = H * dpr; R = Math.min(W, H) * 0.46; cx = W / 2; cy = H / 2;
    };
    const ro = new ResizeObserver(resize); ro.observe(canvas); resize();
    const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; }); io.observe(canvas);

    const tickRing = (r, n, len, lw, rot, amp, seed, al, rgb) => {
      for (const [m, a] of [[3, 0.16], [1, 1]]) {
        ctx.lineWidth = lw * m; ctx.strokeStyle = `rgba(${rgb},${al * a})`; ctx.beginPath();
        for (let i = 0; i < n; i++) {
          const q = rot + (i / n) * TAU, c = Math.cos(q), s = Math.sin(q);
          const L = len * (0.55 + 0.9 * amp * (0.5 + 0.5 * Math.sin(q * 3 + seed + t * 0.8)));
          ctx.moveTo(c * (r - L / 2), s * (r - L / 2)); ctx.lineTo(c * (r + L / 2), s * (r + L / 2));
        }
        ctx.stroke();
      }
    };
    const barRing = (r, n, base, amp, lw, ph, al) => {
      for (const [m, a] of [[2.6, 0.22], [1, 1]]) {
        ctx.lineWidth = lw * m; ctx.strokeStyle = `rgba(${RED},${al * a})`; ctx.beginPath();
        for (let i = 0; i < n; i++) {
          const q = (i / n) * TAU, c = Math.cos(q), s = Math.sin(q);
          const L = base + amp * (0.5 + 0.5 * Math.sin(q * 9 + t * 2.4 + ph) * Math.sin(q * 4 - t * 1.3));
          ctx.moveTo(c * (r - L / 2), s * (r - L / 2)); ctx.lineTo(c * (r + L / 2), s * (r + L / 2));
        }
        ctx.stroke();
      }
    };
    const fan = (a0, span, r0, len, n, rgb, al, id) => {
      ctx.lineWidth = Math.max(1.5, R * 0.008); ctx.strokeStyle = `rgba(${rgb},${al})`; ctx.beginPath();
      for (let j = 0; j < n; j++) {
        const q = a0 + (span * j) / n, c = Math.cos(q), s = Math.sin(q), L = len * (0.4 + 0.6 * h(j * 7.3 + id + Math.floor(t * 6)));
        ctx.moveTo(c * r0, s * r0); ctx.lineTo(c * (r0 + L), s * (r0 + L));
      }
      ctx.stroke();
    };
    const glyph = (ch, s, seed, drop, fr) => {
      const g = FONT[ch]; if (!g) return;
      for (let row = 0; row < 7; row++) for (let col = 0; col < 5; col++)
        if ((g[row] >> (4 - col)) & 1 && h(row * 5 + col + seed + fr) > drop) ctx.fillRect(col * s, row * s, s * 0.8, s * 0.8);
    };

    const frame = (now) => {
      raf = requestAnimationFrame(frame);
      const dt = Math.min(0.05, (now - last) / 1000); last = now;
      if (!visible) return;
      const { scene: sc, speed: sp, progress: pg } = cfg.current;
      t += dt * sp * (reduce ? 0.3 : 1);
      const T = t % 26;
      const tgt = sc === "auto"
        ? { g: bump(T, 4, 5.5, 8, 9.5), w: bump(T, 9, 10.5, 11.5, 13), i: bump(T, 11.5, 13, 16.5, 18), b: bump(T, 17, 18.5, 20.5, 22) }
        : { g: sc === "glitch" ? 1 : 0, w: sc === "warp" ? 1 : 0, i: sc === "iris" ? 1 : 0, b: sc === "bars" ? 1 : 0 };
      for (const k in w) w[k] = sc === "auto" ? tgt[k] : w[k] + (tgt[k] - w[k]) * (1 - Math.exp(-dt * 3));
      const fr = Math.floor(t * 12), ringA = 1 - 0.85 * w.i - 0.35 * w.w - 0.5 * w.b;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.globalCompositeOperation = "source-over"; ctx.fillStyle = "#030004"; ctx.fillRect(0, 0, W, H);
      const hz = ctx.createRadialGradient(cx, H * 0.9, 0, cx, H * 0.9, H * 0.7);
      hz.addColorStop(0, "rgba(60,0,10,.35)"); hz.addColorStop(1, "rgba(60,0,10,0)"); ctx.fillStyle = hz; ctx.fillRect(0, 0, W, H);

      ctx.save(); ctx.translate(cx, cy);
      ctx.rotate(t * 0.05 + w.g * (h(Math.floor(t * 4)) - 0.5) * 0.3);
      const zoom = 1 + 0.06 * Math.sin(t * 0.5) + 0.25 * w.w; ctx.scale(zoom, zoom);
      ctx.globalCompositeOperation = "lighter"; ctx.lineCap = "round";

      // red iris burst
      if (w.i > 0.01) {
        const g0 = R * 0.2, gl = ctx.createRadialGradient(0, 0, g0 * 0.8, 0, 0, R * 0.5);
        gl.addColorStop(0, `rgba(${HOT},${0.7 * w.i})`); gl.addColorStop(0.4, `rgba(255,60,30,${0.35 * w.i})`); gl.addColorStop(1, "rgba(255,30,30,0)");
        ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(0, 0, R * 0.5, 0, TAU); ctx.fill();
        const gc = R * (0.45 + 0.12 * Math.sin(t * 0.6)), gw = R * (0.02 + 0.05 * (0.5 + 0.5 * Math.sin(t * 0.5)));
        ctx.lineWidth = Math.max(1, R * 0.004); ctx.strokeStyle = `rgba(255,45,45,${0.8 * w.i})`; ctx.beginPath();
        for (let i = 0; i < 360; i++) {
          const q = (i / 360) * TAU, c = Math.cos(q), s = Math.sin(q), r1 = R * (0.78 + 0.22 * h(i) + 0.04 * Math.sin(q * 5 + t));
          ctx.moveTo(c * g0, s * g0); ctx.lineTo(c * (gc - gw), s * (gc - gw)); ctx.moveTo(c * (gc + gw), s * (gc + gw)); ctx.lineTo(c * r1, s * r1);
        }
        ctx.stroke();
        for (let k = 0; k < 5; k++) fan(h(k * 3.7) * TAU + t * 0.1, 0.04, R * (0.55 + 0.3 * h(k)), R * 0.1, 3, TEAL, 0.9 * w.i, k);
      }

      // thick bar rings
      if (w.b > 0.01) { barRing(R * 0.42, 150, R * 0.07, R * 0.08, Math.max(2.5, R * 0.011), 0, w.b); barRing(R * 0.62, 170, R * 0.05, R * 0.08, Math.max(2.5, R * 0.011), 2, 0.85 * w.b); }

      // dotted tick rings
      tickRing(R, 260, R * 0.022, Math.max(1.6, R * 0.006), 0, 1, 0, ringA, RED);
      tickRing(R * 0.47, 200, R * 0.03, Math.max(1.6, R * 0.006), -t * 0.05, 1, 2, ringA, RED);
      if (w.g > 0.05) tickRing(R * 0.74, 160, R * 0.015, 1.4, t * 0.08, 0.6, 5, 0.7 * w.g, RED);

      // laser beam sweep
      const ba = t * 0.55 + 1.1 * Math.sin(t * 0.4), r0 = R * 0.06, r1 = R * 1.7, bal = 0.9 * (1 - 0.6 * w.i);
      for (const [lw, al] of [[Math.max(3, R * 0.012), 0.2], [1.2, 1]]) {
        ctx.lineWidth = lw; ctx.strokeStyle = `rgba(255,50,50,${bal * al})`; ctx.beginPath();
        for (let k = 0; k < 6; k++) { const sp = (k - 2.5) * 0.012; ctx.moveTo(Math.cos(ba) * r0, Math.sin(ba) * r0); ctx.lineTo(Math.cos(ba + sp) * r1, Math.sin(ba + sp) * r1); }
        ctx.stroke();
      }
      ctx.lineWidth = 1.4; ctx.strokeStyle = `rgba(${HOT},${bal})`; ctx.beginPath();
      for (let k = 0; k < 6; k++) { ctx.moveTo(Math.cos(ba) * r0, Math.sin(ba) * r0); ctx.lineTo(Math.cos(ba + (k - 2.5) * 0.004) * R * 0.28, Math.sin(ba + (k - 2.5) * 0.004) * R * 0.28); }
      ctx.stroke();

      // teal + white spectrum fans
      const fa = 1 - 0.7 * w.i;
      fan(t * 0.35 + 0.9, 0.55, R * 1.02, R * 0.2, 14, TEAL, 0.9 * fa, 1);
      fan(-t * 0.5 + 3.4, 0.35, R * 0.55, R * 0.14, 9, TEAL, 0.85 * fa, 2);
      fan(t * 0.8 + 5.2, 0.6, R * 0.2, R * 0.3, 16, WHITE, 0.12 + 0.88 * w.w, 3);
      const bq = -t * 0.3 + 2, bx = Math.cos(bq) * R * 0.45, by = Math.sin(bq) * R * 0.45;
      ctx.lineWidth = 1.4; ctx.strokeStyle = "rgba(120,255,220,.9)"; ctx.beginPath(); ctx.moveTo(bx, by - R * 0.05); ctx.lineTo(bx, by); ctx.lineTo(bx + R * 0.05, by); ctx.stroke();

      // dot-matrix glyph clusters + glitch blocks
      const ga = 0.15 + 0.85 * w.g, drop = 0.5 * (1 - w.g) + 0.08;
      for (let id = 0; id < 12; id++) {
        const ang = h(id * 1.3) * TAU + t * 0.1 * (id % 2 ? 1 : -1), rad = R * (0.25 + 0.8 * h(id * 2.7)), s = R * 0.012 * (0.7 + 1.2 * h(id));
        const word = WORDS[id % WORDS.length], jit = w.g * (h(fr + id) - 0.5) * R * 0.02;
        ctx.save(); ctx.translate(Math.cos(ang) * rad + jit, Math.sin(ang) * rad); ctx.rotate(ang + (h(id * 5) > 0.5 ? Math.PI / 2 : 0));
        ctx.fillStyle = `rgba(${RED},${ga})`;
        for (let c = 0; c < word.length; c++) { ctx.save(); ctx.translate(c * 6 * s, 0); glyph(word[c], s, id * 31 + c, drop, fr); ctx.restore(); }
        ctx.restore();
      }
      ctx.fillStyle = "rgba(255,30,50,.22)";
      for (let k = 0; k < 10 * w.g; k++) ctx.fillRect((h(k + fr) - 0.5) * R * 2, (h(k * 3 + fr) - 0.5) * R * 2, R * (0.03 + 0.08 * h(k)), R * 0.03);

      // warp streaks
      if (w.w > 0.01) {
        ctx.lineWidth = 1.4; ctx.strokeStyle = `rgba(${WHITE},${0.9 * w.w})`; ctx.beginPath();
        for (let i = 0; i < 220; i++) {
          const s = (t * 0.5 + h(i)) % 1, q = h(i * 3.3) * TAU, a = R * (0.08 + s * s * 1.7), b = a + R * (0.02 + s * 0.25 * w.w);
          ctx.moveTo(Math.cos(q) * a, Math.sin(q) * a); ctx.lineTo(Math.cos(q) * b, Math.sin(q) * b);
        }
        ctx.stroke();
        tickRing(R * 0.2, 90, R * 0.03, 2, t * 0.3, 1, 1, w.w, RED);
      }

      // progress ring (optional prop)
      if (typeof pg === "number") {
        ctx.lineWidth = Math.max(2, R * 0.01);
        for (let i = 0; i < 120; i++) {
          const q = -Math.PI / 2 + (i / 120) * TAU, on = i / 120 < clamp(pg / 100), c = Math.cos(q), s = Math.sin(q);
          ctx.strokeStyle = on ? `rgba(${TEAL},.95)` : `rgba(${RED},.18)`; ctx.beginPath();
          ctx.moveTo(c * R * 1.13, s * R * 1.13); ctx.lineTo(c * R * 1.17, s * R * 1.17); ctx.stroke();
        }
      }

      // black pupil
      const pa = Math.max(w.i, w.w);
      if (pa > 0.01) { ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = pa; ctx.fillStyle = "#000"; ctx.beginPath(); ctx.arc(0, 0, R * 0.18 * (1 + 0.05 * Math.sin(t * 2)), 0, TAU); ctx.fill(); ctx.globalAlpha = 1; }
      ctx.restore();
    };
    raf = requestAnimationFrame(frame);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); };
  }, []);

  return (
    <div className={className} style={{ position: "relative", width: "100%", height: "100%", minHeight: 320, background: "#030004", overflow: "hidden", ...style }}
      role="img" aria-label={label}>
      <canvas ref={ref} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
    </div>
  );
}
