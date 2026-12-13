'use client';
/**
 * GhostHaunt — standalone, dependency-free (React only) component.
 *
 * Supports both automatic idle haunting (manualOnly={false}) and manual
 * speech-driven summoning (manualOnly={true}) with real-time lip-syncing
 * (`speaking`, `mouthOpen`) and compact lower-right placement (`position="bottom-right"`).
 */
import React, {
  Children,
  cloneElement,
  forwardRef,
  isValidElement,
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from 'react';
import { createPortal } from 'react-dom';

/* ------------------------------------------------------------------ */
/* helpers                                                             */
/* ------------------------------------------------------------------ */
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);

const hexToRgb = (hex) => {
  let h = String(hex).replace('#', '');
  if (h.length === 3) h = h.split('').map((c) => c + c).join('');
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

const GHOST_FONT = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
const SKIP_TAGS = new Set(['script', 'style', 'pre', 'code', 'textarea', 'svg', 'canvas', 'select', 'option']);

/* ------------------------------------------------------------------ */
/* splitting children text into per-character spans                    */
/* ------------------------------------------------------------------ */
function splitText(text) {
  return text.split(/(\s+)/).map((part, i) => {
    if (part === '' || /^\s+$/.test(part)) return part;
    return (
      <span key={i} aria-label={part} style={{ whiteSpace: 'nowrap' }}>
        {Array.from(part).map((c, j) => (
          <span key={j} data-gc="" aria-hidden="true">
            {c}
          </span>
        ))}
      </span>
    );
  });
}

function splitChildren(children) {
  return Children.map(children, (child) => {
    if (typeof child === 'string' || typeof child === 'number') return splitText(String(child));
    if (!isValidElement(child)) return child;
    if (typeof child.type === 'string' && SKIP_TAGS.has(child.type)) return child;
    if (child.props && child.props['data-ghost-ignore'] !== undefined) return child;
    const inner = child.props && child.props.children;
    if (inner == null || typeof inner === 'function') return child;
    return cloneElement(child, undefined, splitChildren(inner));
  });
}

/* ------------------------------------------------------------------ */
/* 3D ghost geometry (points sampled on a ghost-shaped shell)          */
/* ------------------------------------------------------------------ */
const GH = { eyeX: 0.33, eyeY: 0.3, eyeW: 0.19, eyeH: 0.28, mouthY: -0.2, mouthW: 0.12, mouthH: 0.2, R: 0.82 };

function profile(y) {
  if (y > 0.15) {
    const t = (y - 0.15) / 0.85;
    return GH.R * Math.sqrt(Math.max(0, 1 - t * t));
  }
  return GH.R * (1 + 0.04 * Math.sin((y + 1) * 2));
}

function buildGhost(n) {
  const pts = [];
  let guard = 0;
  while (pts.length < n && guard++ < n * 80) {
    // 72%: even spread across the front as seen on screen; 28%: sides/back
    const th = Math.random() < 0.72 ? Math.asin(rand(-1, 1)) : rand(-Math.PI, Math.PI);
    const y = rand(-1, 1);
    const R = profile(y);
    if (R < 0.02) continue;
    const yb = -1 + 0.22 * (0.5 - 0.5 * Math.cos(5 * th)); // scalloped hem
    if (y < yb) continue;
    if (Math.random() > R / GH.R) continue;
    const shell = 1 - Math.pow(Math.random(), 3) * 0.06;
    const r = R * shell;
    const x = r * Math.sin(th);
    const z = r * Math.cos(th);
    let nx = x, ny = Math.max(0, y - 0.15) * 0.9, nz = z;
    const nl = Math.hypot(nx, ny, nz) || 1;
    nx /= nl; ny /= nl; nz /= nl;

    let tag = 0, ex = 0, ey = 0;
    if (z > 0 && Math.abs(th) < 1.2) {
      for (const side of [-1, 1]) {
        const dx = x - side * GH.eyeX, dy = y - GH.eyeY;
        if ((dx / GH.eyeW) ** 2 + (dy / GH.eyeH) ** 2 < 1.9) { tag = 1; ex = dx; ey = dy; }
      }
      if (!tag) {
        const dx = x, dy = y - GH.mouthY;
        // Wide radius (< 3.8) ensures mouthOpen up to 1.4 animates cleanly without clipping
        if ((dx / GH.mouthW) ** 2 + (dy / GH.mouthH) ** 2 < 3.8) { tag = 2; ex = dx; ey = dy; }
      }
    }
    const a = rand(0, Math.PI * 2);
    pts.push({
      x, y, z, nx, ny, nz, th, tag, ex, ey,
      hem: clamp((-0.35 - y) / 0.65, 0, 1),
      seed: Math.random(),
      dx: Math.cos(a), dy: Math.sin(a) - 0.5,
      vis: 1,
    });
  }
  return pts;
}

/* ------------------------------------------------------------------ */
/* component                                                           */
/* ------------------------------------------------------------------ */
const GhostHaunt = forwardRef(function GhostHaunt(props, ref) {
  const {
    children,
    as: Tag = 'div',
    idleMs = 4000,
    lifetime = 0,
    particles,
    accent = '#ffffff',
    body = '#ffffff',
    backdropGlow = null,
    spriteShadow = null,
    size = 0.4,
    anchorX = 0.5,
    anchorY = 0.5,
    position = 'center',
    clipSide = null,
    zIndex = 9999,
    disabled = false,
    manualOnly = false,
    speaking = false,
    mouthOpen,
    getMouthOpen,
    onSummon,
    onDismiss,
    className,
    style,
  } = props;

  const rootRef = useRef(null);
  const canvasRef = useRef(null);
  const apiRef = useRef({});
  const cfg = useRef({});
  cfg.current = {
    idleMs,
    lifetime,
    particles,
    accent,
    body,
    backdropGlow,
    spriteShadow,
    size,
    anchorX,
    anchorY,
    position,
    clipSide,
    disabled,
    manualOnly,
    speaking,
    mouthOpen,
    getMouthOpen,
    onSummon,
    onDismiss,
  };
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);
  useImperativeHandle(ref, () => ({
    summon: () => apiRef.current.summon && apiRef.current.summon(),
    dismiss: () => apiRef.current.dismiss && apiRef.current.dismiss(),
  }), []);

  const content = useMemo(() => (children ? splitChildren(children) : null), [children]);

  useEffect(() => {
    if (!mounted) return undefined;
    const canvas = canvasRef.current;
    const root = rootRef.current;
    if (!canvas || !root) return undefined;
    const ctx = canvas.getContext('2d');
    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const S = {
      mode: 'idle', modeT: 0, parts: [], pts: [], ptsN: 0, g: null,
      timer: 0, raf: 0, last: 0, t: 0,
      mx: null, my: null, lastMove: -99,
      yaw: 0, pitch: 0, ox: 0, mouth: 0.25,
      spin: { on: false, t0: 0, next: 7 },
      blink: { next: 1.5, t0: -1, dur: 0.22 },
      vanish: { next: 9, t0: -1, dur: 2.4, v: 0 },
      cx: 0, cy: 0, scale: 300, vw: 0, vh: 0, dpr: 1, hover: false, lastFont: '',
    };

    /* ---------- glyph sprite cache (fast drawing of thousands of letters) ---------- */
    const sprites = new Map();
    const getSprite = (ch, px, r, g, b, shadow) => {
      const qr = (r | 0) >> 4, qg = (g | 0) >> 4, qb = (b | 0) >> 4;
      const key = ch + px + '.' + qr + '.' + qg + '.' + qb + '.' + (shadow ? 1 : 0);
      let sp = sprites.get(key);
      if (sp) return sp;
      if (sprites.size > 8000) sprites.clear();
      const d = S.dpr;
      const pad = shadow ? 8 : 4;
      const cw = Math.ceil(px * d) + pad, chh = Math.ceil(px * 1.4 * d) + pad;
      const c = document.createElement('canvas');
      c.width = cw; c.height = chh;
      const cc = c.getContext('2d');
      cc.font = `700 ${px * d}px ${GHOST_FONT}`;
      cc.textAlign = 'center';
      cc.textBaseline = 'middle';
      if (shadow) {
        cc.shadowColor = shadow;
        cc.shadowBlur = Math.max(2, px * d * 0.45);
      }
      cc.fillStyle = `rgb(${Math.min(255, qr * 16 + 15)},${Math.min(255, qg * 16 + 15)},${Math.min(255, qb * 16 + 15)})`;
      cc.fillText(ch, cw / 2, chh / 2);
      sp = { c, w: cw / d, h: chh / d };
      sprites.set(key, sp);
      return sp;
    };

    /* ---------- canvas sizing ---------- */
    const resize = () => {
      sprites.clear();
      S.dpr = Math.min(window.devicePixelRatio || 1, 2);
      S.vw = window.innerWidth;
      S.vh = window.innerHeight;
      canvas.width = S.vw * S.dpr;
      canvas.height = S.vh * S.dpr;
      ctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
      if (S.mode !== 'idle') remeasure();
    };

    /* ---------- measuring the page's letters ---------- */
    const remeasure = () => {
      const sx = window.scrollX, sy = window.scrollY;
      S.parts.forEach((p) => {
        if (p.dust || !p.el) return;
        const r = p.el.getBoundingClientRect();
        p.hx = r.left + r.width / 2 + sx;
        p.hy = r.top + r.height / 2 + sy;
      });
    };

    const collect = () => {
      const vw = window.innerWidth, vh = window.innerHeight;
      const sx = window.scrollX, sy = window.scrollY;
      const cache = new Map();
      const reals = [];
      root.querySelectorAll('[data-gc]').forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.bottom < -60 || r.top > vh + 60 || r.right < -60 || r.left > vw + 60) return;
        const host = el.parentElement && el.parentElement.parentElement;
        if (!host) return;
        let st = cache.get(host);
        if (!st) {
          const cs = getComputedStyle(host);
          const m = (cs.color.match(/[\d.]+/g) || [200, 200, 200]).map(Number);
          st = { px: parseFloat(cs.fontSize) || 16, fam: cs.fontFamily, w: cs.fontWeight, rgb: [m[0], m[1], m[2]] };
          cache.set(host, st);
        }
        reals.push({
          el, ch: el.textContent, dust: false,
          hx: r.left + r.width / 2 + sx, hy: r.top + r.height / 2 + sy,
          homePx: st.px, fam: st.fam, w: st.w, hr: st.rgb[0], hg: st.rgb[1], hb: st.rgb[2],
        });
      });

      const N = cfg.current.particles || (vw < 700 ? 8000 : 18000);
      if (S.ptsN !== N) { S.pts = buildGhost(N); S.ptsN = N; }
      S.pts.forEach((p) => { p.vis = 1; });

      // choose which real letters take part
      for (let i = reals.length - 1; i > 0; i--) {
        const j = (Math.random() * (i + 1)) | 0;
        [reals[i], reals[j]] = [reals[j], reals[i]];
      }
      const real = reals.slice(0, Math.floor(N * 0.6));
      const parts = real.slice();
      const alphabet = 'KAVACHAISHIELD01930CYBERSAFETYVEERCIPHER0123456789';
      const fallbackOriginX = cfg.current.position === 'bottom-right' ? sx + vw - 96 : sx + vw / 2;
      const fallbackOriginY = cfg.current.position === 'bottom-right' ? sy + vh - 96 : sy + vh / 2;
      const base = real.length
        ? real
        : [{
            hx: fallbackOriginX,
            hy: fallbackOriginY,
            homePx: 14,
            fam: GHOST_FONT,
            w: '700',
            hr: 255,
            hg: 255,
            hb: 255,
          }];

      const stagger = cfg.current.manualOnly ? 0.35 : 1.1;
      while (parts.length < S.pts.length) {
        const src = base[(Math.random() * base.length) | 0];
        parts.push({
          dust: true, src, el: null,
          ch: real.length ? src.ch || 'x' : alphabet[(Math.random() * alphabet.length) | 0],
          hx: src.hx, hy: src.hy, homePx: src.homePx, fam: src.fam, w: src.w,
          hr: src.hr, hg: src.hg, hb: src.hb,
        });
      }
      parts.forEach((p, i) => {
        p.gi = i;
        p.x = p.hx - sx; p.y = p.hy - sy; p.vx = 0; p.vy = 0; p.z = 0; p.mix = 0;
        p.alpha = p.dust ? 0 : 1;
        p.launched = false;
        p.k = rand(75, 165);
        p.zeta = rand(0.54, 0.8);
        p.delay = rand(0, stagger);
        p.rdelay = rand(0, cfg.current.manualOnly ? 0.25 : 0.45);
      });
      S.parts = parts;
      S.g = {
        x: new Float32Array(parts.length), y: new Float32Array(parts.length),
        z: new Float32Array(parts.length), px: new Float32Array(parts.length),
        r: new Float32Array(parts.length), g: new Float32Array(parts.length),
        b: new Float32Array(parts.length), a: new Float32Array(parts.length),
      };
    };

    /* ---------- state changes ---------- */
    const arm = () => {
      clearTimeout(S.timer);
      if (cfg.current.manualOnly || S.mode !== 'idle' || cfg.current.disabled || reduced) return;
      S.timer = setTimeout(summon, cfg.current.idleMs);
    };

    const finish = () => {
      S.parts.forEach((p) => { if (p.el) p.el.style.opacity = ''; });
      S.parts = [];
      S.mode = 'idle';
      cancelAnimationFrame(S.raf);
      ctx.clearRect(0, 0, S.vw, S.vh);
      cfg.current.onDismiss && cfg.current.onDismiss();
      arm();
    };

    const summon = () => {
      if (cfg.current.disabled) return;
      clearTimeout(S.timer);
      if (S.mode === 'ghost') return;
      if (S.mode === 'return') {
        S.parts.forEach((p) => { if (p.el) p.el.style.opacity = ''; });
        S.parts = [];
        S.mode = 'idle';
        cancelAnimationFrame(S.raf);
      }
      collect();
      if (!S.parts.length) return;
      S.mode = 'ghost';
      S.modeT = performance.now();
      S.last = S.modeT;
      S.mouth = 0.28;
      S.spin.on = false;
      S.spin.next = S.t + rand(5, 8);
      S.blink.next = S.t + 1.2;
      S.vanish.next = S.t + rand(8, 12);
      S.vanish.t0 = -1;
      cfg.current.onSummon && cfg.current.onSummon();
      cancelAnimationFrame(S.raf);
      S.raf = requestAnimationFrame(frame);
    };

    const dismiss = () => {
      clearTimeout(S.timer);
      if (S.mode === 'idle' || S.mode === 'return') return;
      S.mode = 'return';
      S.modeT = performance.now();
      setHover(false);
    };

    const setHover = (h) => {
      if (S.hover === h) return;
      S.hover = h;
      document.documentElement.style.cursor = h ? 'pointer' : '';
    };

    const hit = (x, y) => {
      const dx = (x - S.cx) / (S.scale * 0.85);
      const dy = (y - S.cy) / (S.scale * 1.05);
      return dx * dx + dy * dy < 1;
    };

    /* ---------- main loop ---------- */
    const frame = (now) => {
      if (S.mode === 'idle') return;
      const dt = Math.min(0.033, (now - S.last) / 1000 || 0.016);
      S.last = now;
      S.t += dt;
      const t = S.t;
      const vw = S.vw, vh = S.vh;
      const elapsed = (now - S.modeT) / 1000;
      const c = cfg.current;
      const accentRGB = hexToRgb(c.accent), bodyRGB = hexToRgb(c.body);

      /* camera / placement */
      const isDesktop = vw >= 1024;
      const isBottomRight = c.position === 'bottom-right';
      const hasMouse = S.mx != null && t - S.lastMove < 3.5;

      if (isBottomRight) {
        S.scale = clamp(Math.min(vh * c.size * 0.9, vw * 0.24), 76, 178);
        const scaleNow = S.scale;
        const marginRight = Math.max(vw < 640 ? 96 : 128, scaleNow * 1.05 + 24);
        const marginBottom = Math.max(vw < 640 ? 172 : 196, scaleNow * 1.05 + 124);
        const baseCx = clamp(vw - marginRight, scaleNow + 16, vw - scaleNow - 16);
        const baseCy = clamp(vh - marginBottom, scaleNow + 76, vh - scaleNow - 110);
        const offTarget = hasMouse ? clamp((S.mx - baseCx) * 0.03, -18, 18) : 0;
        S.ox += (offTarget - S.ox) * (1 - Math.exp(-dt * 2.5));
        S.cx = baseCx + Math.sin(t * 0.65) * 6 + S.ox;
        S.cy = baseCy + Math.sin(t * 1.25) * 8;
      } else {
        const ax = isDesktop ? c.anchorX : 0.5;
        const ay = isDesktop ? c.anchorY : 0.5;
        const maxWidthScale = ax !== 0.5 ? vw * 0.21 : vw * 0.4;
        S.scale = Math.min(vh * c.size * 0.9, maxWidthScale);
        const baseCx = vw * ax;
        const offTarget = hasMouse ? (S.mx - baseCx) * 0.04 : 0;
        S.ox += (offTarget - S.ox) * (1 - Math.exp(-dt * 2));
        S.cx = baseCx + Math.sin(t * 0.5) * vw * (ax !== 0.5 ? 0.02 : 0.05) + S.ox;
        S.cy = vh * ay + Math.sin(t * 1.15) * vh * 0.018;
      }

      const scale = S.scale;
      const cx = S.cx, cy = S.cy;

      /* gaze + rotation */
      let ty = hasMouse ? clamp((S.mx - cx) / (vw * 0.5), -0.85, 0.85) * (isBottomRight ? 0.65 : 0.9) : Math.sin(t * 0.6) * (isBottomRight ? 0.25 : 0.55);
      let tp = hasMouse ? clamp((cy - S.my) / (vh * 0.5), -0.85, 0.85) * 0.3 : Math.sin(t * 0.45) * 0.08;
      const k = 1 - Math.exp(-dt * 4);
      S.yaw += (ty - S.yaw) * k;
      S.pitch += (tp - S.pitch) * k;

      let extra = 0;
      if (c.speaking || c.manualOnly) {
        S.spin.on = false;
      } else {
        if (!S.spin.on && t > S.spin.next) { S.spin.on = true; S.spin.t0 = t; }
        if (S.spin.on) {
          const p = (t - S.spin.t0) / 1.7;
          if (p >= 1) { S.spin.on = false; S.spin.next = t + rand(9, 15); }
          else extra = ease(p) * Math.PI * 2;
        }
      }
      const yaw = S.yaw + extra, pitch = S.pitch;

      /* blink */
      const B = S.blink;
      let open = 1;
      if (B.t0 < 0 && t > B.next) B.t0 = t;
      if (B.t0 >= 0) {
        const p = (t - B.t0) / B.dur;
        if (p >= 1) { B.t0 = -1; B.next = t + (Math.random() < 0.25 ? 0.25 : rand(1.8, 4.5)); }
        else open = 1 - 0.94 * Math.sin(Math.PI * p);
      }

      /* mouth lip-sync */
      let targetMouth;
      if (c.speaking) {
        const liveMouth = typeof c.getMouthOpen === 'function' ? c.getMouthOpen() : c.mouthOpen;
        targetMouth = typeof liveMouth === 'number'
          ? clamp(liveMouth, 0.2, 1.4)
          : clamp(0.65 + 0.45 * Math.abs(Math.sin(t * 10)), 0.2, 1.4);
      } else if (c.manualOnly) {
        targetMouth = 0.24;
      } else {
        targetMouth = 0.75 + 0.25 * Math.sin(t * 2.4);
      }
      S.mouth += (targetMouth - S.mouth) * Math.min(1, dt * 26);
      const mouth = S.mouth;

      /* vanish / re-form (disabled while speaking or manualOnly) */
      const V = S.vanish;
      let v = 0;
      if (!c.speaking && !c.manualOnly) {
        if (S.mode === 'ghost' && V.t0 < 0 && elapsed > 3 && t > V.next) V.t0 = t;
        if (V.t0 >= 0) {
          const p = (t - V.t0) / V.dur;
          if (p >= 1) { V.t0 = -1; V.next = t + rand(10, 16); }
          else v = Math.pow(Math.sin(Math.PI * p), 0.7);
        }
      }
      V.v = v;

      /* lifetime */
      if (S.mode === 'ghost' && c.lifetime > 0 && elapsed > 2.5 + c.lifetime / 1000) dismiss();

      /* project ghost points */
      const g = S.g, pts = S.pts, n = Math.min(pts.length, S.parts.length);
      const cyw = Math.cos(yaw), syw = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
      const D = 3.6;
      const basePx = isBottomRight ? clamp(scale * 0.048, 7.5, 12.5) : clamp(scale * 0.028, 6, 10);
      const Lx = -0.65, Ly = 0.45, Lz = 0.62;
      const Ll = Math.hypot(Lx, Ly, Lz);
      for (let i = 0; i < n; i++) {
        const pt = pts[i];
        let want = 1;
        if (pt.tag === 1) {
          const e = (pt.ex / GH.eyeW) ** 2 + (pt.ey / (GH.eyeH * open)) ** 2;
          const q = clamp((e - 1) / 0.5, 0, 1);
          want = q * q * (3 - 2 * q);
        } else if (pt.tag === 2) {
          const e = (pt.ex / (GH.mouthW * mouth)) ** 2 + (pt.ey / (GH.mouthH * mouth)) ** 2;
          const q = clamp((e - 1) / 0.6, 0, 1);
          want = q * q * (3 - 2 * q);
        }
        pt.vis += (want - pt.vis) * Math.min(1, dt * 24);

        const w = pt.hem;
        const yy = pt.y + w * Math.sin(pt.th * 5 + t * 3.4) * 0.045;
        const xx = pt.x + w * Math.sin(t * 2.1 + pt.y * 5) * 0.05 + Math.sin(t * 5 + pt.seed * 40) * 0.004;
        const zz = pt.z + w * Math.cos(t * 1.9 + pt.th * 3) * 0.03;

        const rx = xx * cyw + zz * syw;
        const rz = -xx * syw + zz * cyw;
        const ry = yy * cp + rz * sp;
        const rz2 = -yy * sp + rz * cp;
        const s = D / (D - rz2);
        let X = cx + rx * s * scale;
        let Y = cy - ry * s * scale;

        const nx = pt.nx * cyw + pt.nz * syw;
        const nz1 = -pt.nx * syw + pt.nz * cyw;
        const ny = pt.ny * cp + nz1 * sp;
        const nz = -pt.ny * sp + nz1 * cp;
        const diff = Math.max(0, (nx * Lx + ny * Ly + nz * Lz) / Ll);
        const rim = Math.pow(1 - clamp(nz, 0, 1), 1.8) * clamp(0.4 - nx * 1.1, 0, 1.2);
        const lum = 0.78 + 0.22 * diff;
        const rr = clamp(bodyRGB[0] * lum * (1 - rim * 0.45) + accentRGB[0] * rim, 0, 255);
        const gg = clamp(bodyRGB[1] * lum * (1 - rim * 0.45) + accentRGB[1] * rim, 0, 255);
        const bb = clamp(bodyRGB[2] * lum * (1 - rim * 0.45) + accentRGB[2] * rim, 0, 255);

        const depth = clamp((rz2 + 0.85) / 1.7, 0, 1);
        const fq = clamp((nz + 0.45) / 0.4, 0, 1);
        let a = (0.88 + 0.12 * depth) * (fq * fq * (3 - 2 * fq)) * pt.vis;
        if (v > 0) {
          const vk = clamp(v * 1.7 - pt.seed * 0.7, 0, 1);
          X += pt.dx * vk * scale * 1.3;
          Y += pt.dy * vk * scale * 1.3;
          a *= 1 - vk;
        }
        g.x[i] = X; g.y[i] = Y; g.z[i] = rz2;
        g.px[i] = basePx * s;
        g.r[i] = rr; g.g[i] = gg; g.b[i] = bb; g.a[i] = a;
      }

      /* update particles */
      const sx = window.scrollX, sy = window.scrollY;
      const parts = S.parts;
      let remaining = 0;
      for (let i = 0; i < parts.length; i++) {
        const p = parts[i];
        const src = p.src || p;
        const hx = src.hx - sx, hy = src.hy - sy;
        let tx = hx, tyy = hy, tz = 0, tm = 0, ta = p.dust ? 0 : 1;
        let toGhost = false;

        if (S.mode === 'ghost') {
          if (!p.launched && elapsed >= p.delay) {
            p.launched = true; p.x = hx; p.y = hy; p.vx = 0; p.vy = 0; p.z = 0; p.mix = 0;
            p.alpha = p.dust ? 0 : 1;
            if (p.el) p.el.style.opacity = '0';
          }
          if (!p.launched) { p.x = hx; p.y = hy; continue; }
          toGhost = true;
        } else {
          if (!p.launched) continue;
          toGhost = elapsed < p.rdelay;
        }

        if (toGhost) {
          tx = g.x[i]; tyy = g.y[i]; tz = g.z[i]; tm = 1; ta = g.a[i];
        }

        const kk = p.k * (1 + 2.5 * p.mix);
        const cc = 2 * Math.sqrt(kk) * (p.zeta + 0.3 * p.mix);
        p.vx += (kk * (tx - p.x) - cc * p.vx) * dt;
        p.vy += (kk * (tyy - p.y) - cc * p.vy) * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.z += (tz - p.z) * Math.min(1, dt * 5);
        p.mix += (tm - p.mix) * Math.min(1, dt * (tm > p.mix ? 3.2 : 4.5));
        p.alpha += (ta - p.alpha) * Math.min(1, dt * 9);

        if (S.mode === 'return' && !toGhost) {
          const near = Math.abs(tx - p.x) < 0.8 && Math.abs(tyy - p.y) < 0.8 && Math.abs(p.vx) + Math.abs(p.vy) < 24;
          if ((!p.dust && near) || (p.dust && p.alpha < 0.03)) {
            p.launched = false;
            p.mix = 0; p.z = 0;
            if (p.el) p.el.style.opacity = '';
            continue;
          }
        }
        remaining++;
      }

      /* draw */
      ctx.clearRect(0, 0, vw, vh);
      const useClip = !isBottomRight && isDesktop && (c.clipSide === 'left' || c.clipSide === 'right');
      if (useClip) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(c.clipSide === 'left' ? 0 : vw / 2, 0, vw / 2, vh);
        ctx.clip();
      }
      const glow = (S.mode === 'ghost' ? Math.min(1, elapsed / 0.5) : Math.max(0, 1 - elapsed / 0.5)) * (1 - v);
      if (glow > 0.01) {
        const glowRGB = c.backdropGlow ? hexToRgb(c.backdropGlow) : accentRGB;
        const glowAlpha = c.backdropGlow ? 0.36 * glow : 0.24 * glow;
        const gr = ctx.createRadialGradient(cx, cy, 0, cx, cy, scale * 1.55);
        gr.addColorStop(0, `rgba(${glowRGB[0]},${glowRGB[1]},${glowRGB[2]},${glowAlpha})`);
        gr.addColorStop(0.65, `rgba(${glowRGB[0]},${glowRGB[1]},${glowRGB[2]},${glowAlpha * 0.4})`);
        gr.addColorStop(1, `rgba(${glowRGB[0]},${glowRGB[1]},${glowRGB[2]},0)`);
        ctx.fillStyle = gr;
        ctx.fillRect(0, 0, vw, vh);
      }
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      for (let pass = 0; pass < 2; pass++) {
        for (let i = 0; i < parts.length; i++) {
          const p = parts[i];
          if (!p.launched) continue;
          if ((p.z < 0) !== (pass === 0)) continue;
          const a = p.alpha;
          if (a < 0.02) continue;
          const m = p.mix;
          if (m > 0.85) {
            const sp = getSprite(p.ch, Math.round(g.px[i]), g.r[i], g.g[i], g.b[i], c.spriteShadow);
            ctx.globalAlpha = a;
            ctx.drawImage(sp.c, p.x - sp.w / 2, p.y - sp.h / 2, sp.w, sp.h);
            continue;
          }
          ctx.globalAlpha = 1;
          const px = Math.round(lerp(p.homePx, g.px[i], m) * 2) / 2;
          const font = m < 0.5 ? `${p.w} ${px}px ${p.fam}` : `700 ${px}px ${GHOST_FONT}`;
          if (font !== S.lastFont) { ctx.font = font; S.lastFont = font; }
          ctx.fillStyle = `rgba(${lerp(p.hr, g.r[i], m) | 0},${lerp(p.hg, g.g[i], m) | 0},${lerp(p.hb, g.b[i], m) | 0},${a.toFixed(2)})`;
          ctx.fillText(p.ch, p.x, p.y);
        }
      }

      ctx.globalAlpha = 1;
      if (useClip) ctx.restore();
      if (S.mode === 'return' && (remaining === 0 || elapsed > 1.2)) { finish(); return; }
      S.raf = requestAnimationFrame(frame);
    };

    /* ---------- events ---------- */
    const onMove = (e) => {
      S.mx = e.clientX; S.my = e.clientY; S.lastMove = S.t;
      if (S.mode === 'ghost') setHover(hit(e.clientX, e.clientY));
      else arm();
    };
    const onDown = (e) => {
      if (S.mode === 'ghost') {
        S.mx = e.clientX; S.my = e.clientY;
        if (hit(e.clientX, e.clientY)) dismiss();
      } else arm();
    };
    const onKey = (e) => {
      if (S.mode === 'ghost' && e.key === 'Escape') dismiss();
      else arm();
    };
    const onActivity = () => arm();

    apiRef.current = { summon, dismiss };
    resize();
    arm();
    window.addEventListener('resize', resize);
    window.addEventListener('pointermove', onMove, { passive: true });
    window.addEventListener('pointerdown', onDown, { passive: true });
    window.addEventListener('keydown', onKey);
    window.addEventListener('wheel', onActivity, { passive: true });
    window.addEventListener('scroll', onActivity, { passive: true });
    window.addEventListener('touchstart', onActivity, { passive: true });

    return () => {
      clearTimeout(S.timer);
      cancelAnimationFrame(S.raf);
      S.parts.forEach((p) => { if (p.el) p.el.style.opacity = ''; });
      document.documentElement.style.cursor = '';
      window.removeEventListener('resize', resize);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerdown', onDown);
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('wheel', onActivity);
      window.removeEventListener('scroll', onActivity);
      window.removeEventListener('touchstart', onActivity);
      apiRef.current = {};
    };
  }, [mounted]);

  return (
    <>
      <Tag ref={rootRef} className={className} style={style}>
        {content}
      </Tag>
      {mounted &&
        createPortal(
          <canvas
            ref={canvasRef}
            data-testid="ghost-haunt-canvas"
            aria-hidden="true"
            style={{ position: 'fixed', inset: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex }}
          />,
          document.body
        )}
    </>
  );
});

export default GhostHaunt;
export { GhostHaunt };
