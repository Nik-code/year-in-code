import { useEffect, useRef } from 'react';

// Contour bands (DESIGN.md 7.1): a smooth greyscale height field, coloured through an ordered
// palette so equal heights share a colour. The field is drawn on a small canvas; CSS blurs
// the upscaled result so no band has a hard edge.

export type Colourway = 'cw1' | 'cw2' | 'cw3';

export const CW: Record<Colourway, string[]> = {
  cw1: ['#1C1C1C', '#34286A', '#4C3BCB', '#7196CA', '#629461', '#528529', '#BBE7E1', '#EAC775'],
  cw2: ['#1C1C1C', '#2A411D', '#4A802A', '#D24643', '#8476EF', '#9CBDF7', '#BDF3FB', '#38C9C3'],
  cw3: ['#1C1C1C', '#482122', '#A54939', '#A26638', '#2FCA47', '#1DA993', '#4C9DF3', '#9FEDFC', '#9AB6FB'],
};

export const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

const hex = (h: string) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

// 256 entries. Each stop holds a plateau and blends into the next over the middle third of its
// segment, which is what makes a band stack instead of a plain gradient.
const lutCache = new Map<string, Uint8ClampedArray>();
export function lut(cw: Colourway): Uint8ClampedArray {
  const hit = lutCache.get(cw);
  if (hit) return hit;
  const stops = CW[cw].map(hex);
  const out = new Uint8ClampedArray(256 * 3);
  for (let i = 0; i < 256; i++) {
    const p = (i / 255) * (stops.length - 1);
    const k = Math.min(stops.length - 2, Math.floor(p));
    const f = smooth(0.3, 0.7, p - k);
    for (let c = 0; c < 3; c++) out[i * 3 + c] = stops[k][c] + (stops[k + 1][c] - stops[k][c]) * f;
  }
  lutCache.set(cw, out);
  return out;
}

// dx, dy are points from the centre of the 440 x 956 canvas. t is seconds since the page landed.
export type Field = (dx: number, dy: number, t: number) => number;

const hash = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

// Arc stacks: flattened rings around the centre, seen as mirrored crescents top and bottom.
const arcs: Field = (dx, dy, t) => {
  const grow = smooth(0.1, 1.3, t);
  const r = Math.hypot(dx * 1.25, dy);
  const ring = 0.5 - 0.5 * Math.cos(((r - t * 17) / 66) * Math.PI * 2);
  const lens = Math.exp(-Math.pow(dx / (62 + Math.max(0, r - 235) * 0.95), 2));
  const reach = smooth(190, 240, Math.abs(dy)) * (1 - smooth(260 + 420 * grow, 330 + 420 * grow, r));
  const amp = 0.76 + 0.24 * smooth(400, 480, r);
  return Math.pow(ring, 0.6) * lens * reach * amp * (0.25 + 0.75 * grow);
};

// Diagonal flow: fingers stretched along a 25 degree diagonal, one cluster top-left, one bottom.
const C25 = Math.cos(-0.44), S25 = Math.sin(-0.44);
const finger = (dx: number, dy: number, cx: number, cy: number, len: number, wid: number, ph: number, t: number) => {
  const x = dx - cx, y = dy - cy;
  const u = x * C25 - y * S25;
  const w = x * S25 + y * C25 + 26 * Math.sin(u / 95 + ph + t * 0.35);
  return Math.exp(-Math.pow(w / wid, 2) - Math.pow(u / len, 2));
};
const diagonal: Field = (dx, dy, t) => {
  const grow = smooth(0, 1.1, t);
  const breathe = 1 + 0.06 * Math.sin(t * 0.9);
  const L = (0.35 + 0.65 * grow) * breathe;
  const v =
    finger(dx, dy, -230, -430, 300 * L, 70, 0.0, t) +
    0.8 * finger(dx, dy, -120, -330, 210 * L, 44, 1.7, t) +
    0.55 * finger(dx, dy, 60, -470, 170 * L, 40, 3.1, t) +
    finger(dx, dy, 170, 440, 320 * L, 76, 2.2, t) +
    0.75 * finger(dx, dy, 20, 350, 200 * L, 42, 4.0, t) +
    0.5 * finger(dx, dy, 250, 300, 150 * L, 36, 5.2, t);
  return Math.min(1, v) * smooth(150, 250, Math.abs(dy)) * (0.3 + 0.7 * grow);
};

// Iso-glows: free ellipses, each a full band stack, tilted about 15 degrees, bobbing slowly.
const C15 = Math.cos(0.26), S15 = Math.sin(0.26);
const glow = (dx: number, dy: number, cx: number, cy: number, a: number, b: number, ph: number, t: number) => {
  const bob = Math.sin((t / 3.5) * Math.PI * 2 + ph);
  const k = 1 + 0.1 * bob;
  const x = dx - cx, y = dy - cy + 35 * bob;
  const u = x * C15 + y * S15, w = -x * S15 + y * C15;
  return Math.exp(-(Math.pow(u / (a * k), 2) + Math.pow(w / (b * k), 2)));
};
const glows: Field = (dx, dy, t) => {
  const grow = smooth(0, 1.0, t);
  const v =
    glow(dx, dy, -150, -330, 150, 110, 0, t) +
    glow(dx, dy, 160, -400, 95, 70, 2.1, t) * 0.8 +
    glow(dx, dy, 150, 330, 165, 120, 3.4, t) +
    glow(dx, dy, -170, 420, 100, 72, 5.0, t) * 0.8;
  return Math.min(1, v * 1.05) * grow * smooth(120, 230, Math.abs(dy));
};

// Rings: thin concentric rings at a steep tilt, one disc low and one high.
const disc = (dx: number, dy: number, cx: number, cy: number, t: number, dir: number) => {
  const r = Math.hypot(dx - cx, (dy - cy) * 3.1);
  const line = Math.pow(0.5 + 0.5 * Math.cos(r / 15 - t * 1.4 * dir), 3);
  const body = smooth(40, 120, r) * (1 - smooth(380, 560, r));
  return (0.18 + 0.82 * line) * body;
};
const rings: Field = (dx, dy, t) => {
  const grow = smooth(0, 1.0, t);
  const v = disc(dx, dy, 40, 370, t, 1) + disc(dx, dy, -60, -410, t, -1) * 0.85;
  return Math.min(1, v) * grow * smooth(160, 250, Math.abs(dy));
};

// Portal: a stadium 337 x 652 with a crisp inner edge and bands radiating from its rim.
const portal: Field = (dx, dy, t) => {
  const d = Math.hypot(dx, Math.max(Math.abs(dy) - 157.5, 0)) - 168.5;
  if (d < 0) return 0;
  const grow = smooth(0, 1.2, t);
  const crestY = -520 + ((t * 280) % 1500);
  const crest = Math.exp(-Math.pow((dy - crestY) / 110, 2));
  const fall = Math.exp(-d / (70 + 60 * crest));
  return Math.min(1, fall * (0.72 + 0.28 * crest)) * grow;
};

// Starburst: tapered streaks from a vanishing point, thick head outside, needle tail inward.
const starburst: Field = (dx, dy, t) => {
  const r = Math.hypot(dx, dy);
  if (r < 70) return 0;
  const ang = Math.atan2(dy, dx) + Math.PI;
  const N = 34;
  const slot = (ang / (Math.PI * 2)) * N;
  const id = Math.floor(slot);
  const off = slot - id - 0.5;
  const h = hash(id), h2 = hash(id + 91);
  const head = 120 + (((h + t * (0.25 + 0.5 * h2)) % 1) * 620);
  const width = 0.1 + 0.26 * h2;
  const across = Math.exp(-Math.pow(off / (width * (0.35 + r / 700)), 2));
  const along = r < head ? Math.exp(-(head - r) / (90 + 140 * h)) : Math.exp(-Math.pow((r - head) / 14, 2));
  return across * along * smooth(70, 190, r) * smooth(0, 0.8, t);
};

// Corner glows: quiet violet light in two corners, for stories that carry an object.
const corners: Field = (dx, dy, t) => {
  const b = 1 + 0.08 * Math.sin(t * 0.8);
  const a = Math.exp(-Math.hypot(dx + 250, dy + 500) / (190 * b));
  const c = Math.exp(-Math.hypot(dx - 250, dy - 500) / (205 * b));
  return Math.min(0.27, Math.max(0, (a + c) * 0.62 - 0.13)) * smooth(0, 0.9, t);   // the middle stays ground
};

// Halo: one centred band stack behind a hero object or a big cover.
const halo: Field = (dx, dy, t) => {
  const grow = smooth(0, 0.9, t);
  const r = Math.hypot(dx, (dy + 20) * 0.92);
  const breathe = 1 + 0.05 * Math.sin(t * 1.3);
  return Math.exp(-Math.pow(r / (205 * grow * breathe + 1), 2)) * grow * 0.92;
};

// Spot: a tight band stack behind a big cover, with a steep edge so the text around it stays on ground.
const spot: Field = (dx, dy, t) => {
  const grow = smooth(0, 0.8, t);
  const r = Math.hypot(dx * 0.95, dy + 56);
  return Math.exp(-Math.pow(r / (178 * grow * (1 + 0.04 * Math.sin(t * 1.3)) + 1), 4)) * grow * 0.92;
};

// Orb: a crisp disc filled with flowing bands, used by the splash.
const orb: Field = (dx, dy, t) => {
  const r = Math.hypot(dx, dy);
  const wipe = smooth(0, 0.45, t);
  if (r > 193 * wipe) return 0;
  const flow = Math.sin(dx / 70 + 1.6 * Math.sin(dy / 85 + t * 0.9) + t * 0.6);
  const swirl = Math.sin(Math.hypot(dx + 60, dy - 40) / 48 - t * 1.1);
  return 0.14 + 0.86 * (0.5 + 0.25 * flow + 0.25 * swirl);
};

export const FORMS = { arcs, diagonal, glows, rings, portal, starburst, corners, halo, spot, orb } as const;
export type Form = keyof typeof FORMS;

// 0.4 scale: the CSS blur hides the difference and the field costs a third less than at half scale
const W = 176, H = 382, K = 440 / W;

interface BandsProps {
  form: Form | Field;
  cw: Colourway;
  /** 0 to 1 multiplier on the field, for dimming the art under an object. */
  level?: number;
  /** Stop time at this many seconds: a frozen frame of the field. */
  freezeAt?: number;
}

export function Bands({ form, cw, level = 1, freezeAt }: BandsProps) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const cv = ref.current;
    const ctx = cv?.getContext('2d');
    if (!cv || !ctx) return;
    const field = typeof form === 'function' ? form : FORMS[form];
    const table = lut(cw);
    const img = ctx.createImageData(W, H);
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const t0 = performance.now();
    let raf = 0, last = -1;

    const paint = (t: number) => {
      const breathe = 1 + 0.04 * Math.sin(t * 1.9);   // stands in for loudness: a swell, never a beat
      const d = img.data;
      for (let y = 0, i = 0; y < H; y++) {
        const dy = (y - H / 2) * K;
        for (let x = 0; x < W; x++, i += 4) {
          const v = field((x - W / 2) * K, dy, t) * level * breathe;
          const k = (v <= 0 ? 0 : v >= 1 ? 255 : (v * 255) | 0) * 3;
          d[i] = table[k]; d[i + 1] = table[k + 1]; d[i + 2] = table[k + 2]; d[i + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
    };

    const loop = (now: number) => {
      const t = (now - t0) / 1000;
      if (now - last > 42) {                           // bands drift slowly: about 24 frames a second is plenty
        last = now;
        paint(freezeAt !== undefined ? Math.min(t * 3, freezeAt) : still ? 2.5 : t);
      }
      const done = (freezeAt !== undefined && t * 3 >= freezeAt) || (still && t > 0.1);
      if (!done) raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [form, cw, level, freezeAt]);

  return <canvas ref={ref} className="bands" width={W} height={H} aria-hidden="true" />;
}

// A still square of band art for a cover, drawn once and cached as a data URL.
const coverCache = new Map<string, string>();
export function coverArt(seed: string, cw: Colourway): string {
  const key = `${seed}|${cw}`;
  const hit = coverCache.get(key);
  if (hit) return hit;
  const S = 300, Z = S / 120;
  const cv = document.createElement('canvas');
  cv.width = cv.height = S;
  const ctx = cv.getContext('2d')!;
  const img = ctx.createImageData(S, S);
  const table = lut(cw);
  let n = 0;
  for (const ch of seed) n = (n * 31 + ch.charCodeAt(0)) % 9973;
  const blobs = [0, 1, 2].map(i => ({
    x: hash(n + i * 7) * S, y: hash(n + i * 13 + 3) * S,
    a: (30 + hash(n + i * 17 + 5) * 50) * Z, b: (22 + hash(n + i * 19 + 9) * 36) * Z, th: hash(n + i * 23) * Math.PI,
    c: 0, s: 0,
  }));
  for (const b of blobs) { b.c = Math.cos(b.th); b.s = Math.sin(b.th); }
  for (let y = 0, i = 0; y < S; y++) {
    for (let x = 0; x < S; x++, i += 4) {
      let v = 0;
      for (const b of blobs) {
        const X = x - b.x, Y = y - b.y;
        const u = X * b.c + Y * b.s, w = -X * b.s + Y * b.c;
        v += Math.exp(-(Math.pow(u / b.a, 2) + Math.pow(w / b.b, 2)));
      }
      const g = (hash(x * 12.9898 + y * 78.233 + n) - 0.5) * 0.07;   // printed-in grain
      const k = Math.max(0, Math.min(255, ((Math.min(1, v * 0.95) + g) * 255) | 0)) * 3;
      img.data[i] = table[k]; img.data[i + 1] = table[k + 1]; img.data[i + 2] = table[k + 2]; img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const url = cv.toDataURL('image/jpeg', 0.9);
  coverCache.set(key, url);
  return url;
}
