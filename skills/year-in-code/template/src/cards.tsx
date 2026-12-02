import { useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode, type RefObject, createContext, useContext } from 'react';
import { Bands, coverArt, type Colourway } from './Bands';
import './cards.css';

// T11: a foil pack that launches, tears and drops away, a stack of five trading cards, and a
// number-one reveal. Geometry follows DESIGN.md 7.3 and 8.4 and sections/s10: card 349 x 489 with a
// 120 pt top-left arc and a stepped tab; cards behind sit at +9.5, +10.

export interface CardItem {
  name: string;
  tool: string;
  cw: Colourway;
  share: string;
  tokens: string;
  power: number;
  back: [string, string][];
  footer: [string, string];
}

const ORDINAL = ['1ST', '2ND', '3RD', '4TH', '5TH'];
const GOLD_TAB = 'linear-gradient(#F2B85A, #CC9D75 30%, #A27F94 55%, #8169B5 78%, #6354D0)';
const COOL_TAB = 'linear-gradient(#423A89, #6458D2 8%, #6D7DE0 34%, #7DAFEB 56%, #BEB595 80%, #EABA63)';

const Mark = () => (
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7l5 5-5 5M13 17h6" /></svg>
);

const rnd = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

/** Plus-sign dust, densest along a diagonal band through the lower half of the card. */
function Dust({ count, seed }: { count: number; seed: number }) {
  const bits = useMemo(() => Array.from({ length: count }, (_, n) => {
    const u = rnd(seed + n * 3.1), v = (rnd(seed + n * 7.7) - 0.5) * 0.5;
    return {
      left: 14 + u * 270, top: 250 + (1 - u) * 150 + v * 190,
      size: 2 + rnd(seed + n * 1.3) * 5, opacity: 0.12 + rnd(seed + n * 9.1) * 0.45,
      delay: `${Math.round(rnd(seed + n * 5.3) * 2600)}ms`, twinkle: rnd(seed + n * 2.9) > 0.55,
      hue: ['#fff', '#F7C673', '#F5B7D9'][n % 3],
    };
  }), [count, seed]);
  return (
    <div className="tc-dust" aria-hidden="true">
      {bits.map((b, n) => (
        <i key={n} className={b.twinkle ? 'tw' : ''}
          style={{ left: b.left, top: b.top, width: b.size, height: b.size, opacity: b.opacity, color: b.hue, animationDelay: b.delay }} />
      ))}
    </div>
  );
}

/** Drives the foil: a light position and a small tilt, from the pointer or an idle drift. */
function useFoil(ref: RefObject<HTMLDivElement | null>, on: boolean) {
  const ptr = useRef<{ x: number; y: number } | null>(null);
  useEffect(() => {
    if (!on) return;
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const t0 = performance.now();
    let raf = 0, cx = 50, cy = 50;
    const tick = (now: number) => {
      const t = (now - t0) / 1000;
      const tx = ptr.current ? ptr.current.x : still ? 38 : 50 + 40 * Math.sin(t * 0.8);
      const ty = ptr.current ? ptr.current.y : still ? 34 : 50 + 32 * Math.cos(t * 0.62);
      cx += (tx - cx) * 0.1; cy += (ty - cy) * 0.1;
      const el = ref.current;
      if (el) {
        el.style.setProperty('--mx', `${cx.toFixed(1)}%`);
        el.style.setProperty('--my', `${cy.toFixed(1)}%`);
        el.style.setProperty('--ry', `${(((cx - 50) / 50) * 8).toFixed(2)}deg`);
        el.style.setProperty('--rx', `${((-(cy - 50) / 50) * 6).toFixed(2)}deg`);
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [on, ref]);
  return {
    onPointerMove: (e: React.PointerEvent) => {
      if (e.buttons) return;
      const r = e.currentTarget.getBoundingClientRect();
      ptr.current = { x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100 };
    },
    onPointerLeave: () => { ptr.current = null; },
  };
}

interface FaceProps { c: CardItem; rank: number }
const Year = createContext(0);

function Tab({ c, rank }: FaceProps) {
  const year = useContext(Year);
  return (
    <div className="tc-tabtext">
      <span className="disc"><Mark /></span>
      <span className="wm cond"><b>{year}</b>IN CODE</span>
      <span className="ord">{ORDINAL[rank]} TOP MODEL</span>
      <span className="hair" />
      <span className="score">{c.power}</span>
    </div>
  );
}

function Shapes() {
  return (
    <div className="tc-shapes">
      <div className="tc-plate">
        <div className="h-base" /><div className="h-foil" /><div className="h-lines" /><div className="h-glitter" /><div className="h-glare" />
        <div className="tc-sheen" />
      </div>
      <div className="tc-tab"><div className="frost" /></div>
    </div>
  );
}

function Front({ c, rank }: FaceProps) {
  return (
    <div className="tc-face front">
      <Shapes />
      <Dust count={rank === 0 ? 90 : rank === 4 ? 26 : 46} seed={rank * 17 + 3} />
      <div className="tc-photo"><i style={{ backgroundImage: `url(${coverArt(c.name, c.cw)})` }} /></div>
      <div className="tc-name cond">{c.name}</div>
      <div className="tc-rule" />
      <dl className="tc-stats">
        <div><dt>Output share</dt><dd className="cond">{c.share}</dd></div>
        <div><dt>Tokens written</dt><dd className="cond">{c.tokens}</dd><em>{c.tool}</em></div>
      </dl>
      <Tab c={c} rank={rank} />
    </div>
  );
}

function Back({ c, rank }: FaceProps) {
  return (
    <div className="tc-face back">
      <Shapes />
      <Dust count={18} seed={rank * 29 + 11} />
      <div className="tc-name cond">{c.name}</div>
      <div className="tc-rule" />
      <dl className="tc-stats">
        {c.back.map(([k, v]) => {
          const [main, frac] = v.split('/');
          return <div key={k}><dt>{k}</dt><dd className="cond">{main}{frac && <small>/{frac}</small>}</dd></div>;
        })}
      </dl>
      <div className="tc-foot">
        <i style={{ backgroundImage: `url(${coverArt(c.name, c.cw)})` }} />
        <div><span>{c.footer[0]}</span><b className="cond">{c.footer[1]}</b></div>
      </div>
      <Tab c={c} rank={rank} />
    </div>
  );
}

/** A four-point chrome star: concave sides, taller than wide, never rotated. */
function Star({ x, y, w, delay }: { x: number; y: number; w: number; delay: number }) {
  const id = `st${Math.round(x)}-${Math.round(y)}`;
  return (
    <svg className={`star ${w < 20 ? 'tw' : ''}`} viewBox="-30 -50 60 100" width={w} height={w * 1.667}
      style={{ left: x - w / 2, top: y - w * 0.833, animationDelay: `${delay}ms, ${delay + 500}ms` }} aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#E8803A" /><stop offset=".2" stopColor="#0E4FD0" /><stop offset=".4" stopColor="#46C0D7" />
          <stop offset=".5" stopColor="#F4EEDC" /><stop offset=".62" stopColor="#1E6FE0" /><stop offset=".85" stopColor="#0E4FD0" />
          <stop offset="1" stopColor="#E8803A" />
        </linearGradient>
        <linearGradient id={`${id}v`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F4EEDC" stopOpacity=".95" /><stop offset=".35" stopColor="#F4EEDC" stopOpacity="0" />
          <stop offset=".65" stopColor="#E8803A" stopOpacity="0" /><stop offset="1" stopColor="#E8803A" stopOpacity=".9" />
        </linearGradient>
      </defs>
      <path d="M0-48C2.4-12 7-3.6 29 0 7 3.6 2.4 12 0 48-2.4 12-7 3.6-29 0-7-3.6-2.4-12 0-48Z" fill={`url(#${id})`} stroke="#2B2B2B" strokeWidth=".8" />
      <path d="M0-48C2.4-12 7-3.6 29 0 7 3.6 2.4 12 0 48-2.4 12-7 3.6-29 0-7-3.6-2.4-12 0-48Z" fill={`url(#${id}v)`} />
      <path d="M0-30C.8-8 2.4-2 12 0 2.4 2 .8 8 0 30-.8 8-2.4 2-12 0-2.4-2-.8-8 0-30Z" fill="#fff" opacity=".85" />
    </svg>
  );
}
const STARS: [number, number, number][] = [
  [313, 328, 57], [63, 510, 57], [317, 782, 57], [73, 312, 30], [83, 483, 28], [363, 777, 30],
  [422, 202, 18], [425, 288, 16], [425, 502, 18], [60, 637, 16], [10, 663, 15], [222, 248, 14],
];

type Phase = 'pack' | 'torn' | 'cards' | 'reveal' | 'done';

interface PackProps { cards: CardItem[]; year: number; title: [string, string, string]; caption: (c: CardItem) => ReactNode; heading: string }

export function CardPack({ cards, year, title, caption, heading }: PackProps) {
  // cards arrive best first; the stack deals rank five on top and ends on number one
  const order = useMemo(() => cards.map((c, rank) => ({ c, rank })).reverse(), [cards]);
  const last = order.length - 1;
  const [phase, setPhase] = useState<Phase>('pack');
  const [gone, setGone] = useState<number[]>([]);
  const [flipped, setFlipped] = useState(false);
  const [holo, setHolo] = useState(false);
  const [dx, setDx] = useState(0);
  const from = useRef<number | null>(null);
  const moved = useRef(false);
  const topRef = useRef<HTMLDivElement>(null);
  const top = gone.length;
  const foil = useFoil(topRef, phase === 'cards' || phase === 'done');

  const rip = (e: React.PointerEvent) => {
    e.stopPropagation();
    if (phase === 'pack') setPhase('torn');
  };
  useEffect(() => {
    if (phase === 'torn') { const id = setTimeout(() => setPhase('cards'), 1150); return () => clearTimeout(id); }
    if (phase === 'reveal') {
      const a = setTimeout(() => setHolo(true), 2200), b = setTimeout(() => setPhase('done'), 3300);
      return () => { clearTimeout(a); clearTimeout(b); };
    }
  }, [phase]);

  const fling = (dir: number) => {
    if (top >= last) return;
    setGone(g => [...g, dir]); setFlipped(false);
    if (top + 1 === last) setTimeout(() => setPhase('reveal'), 260);
  };
  const drag = {
    onPointerDown: (e: React.PointerEvent) => {
      e.stopPropagation(); from.current = e.clientX; moved.current = false;
      e.currentTarget.setPointerCapture(e.pointerId);
    },
    onPointerMove: (e: React.PointerEvent) => {
      if (from.current === null) { foil.onPointerMove(e); return; }
      const x = e.clientX - from.current;
      if (Math.abs(x) > 6) moved.current = true;
      if (top < last) setDx(x);
    },
    onPointerUp: (e: React.PointerEvent) => {
      e.stopPropagation();
      if (from.current === null) return;
      const x = e.clientX - from.current;
      from.current = null; setDx(0);
      if (Math.abs(x) > 60) fling(Math.sign(x)); else if (!moved.current && phase !== 'reveal') setFlipped(f => !f);
    },
    onPointerLeave: foil.onPointerLeave,
  };

  const dealt = phase === 'cards' || phase === 'reveal' || phase === 'done';
  const solo = phase === 'reveal' || phase === 'done';
  const best = order[last].c;

  return (
    <Year value={year}>
    <div className={`t11 ph-${phase}`}>
      <Bands form="corners" cw="cw1" />
      <div className="reveal-glow" />

      {phase !== 'reveal' && phase !== 'done' && dealt && (
        <p key={top} className="center ranklabel wide black">#{order.length - top}</p>
      )}
      {solo && holo && (
        <>
          <h2 className="center toptitle wide black">{heading}</h2>
          <p className="center topcap body">{caption(best)}</p>
        </>
      )}

      <div className={`deck ${dealt ? 'up' : ''}`}>
        {order.map(({ c, rank }, n) => {
          const depth = n - top;
          if (depth > 4) return null;
          const out = depth < 0, isTop = depth === 0, number1 = n === last;
          const x = solo && number1 ? 45 : 26.7 + top * 4.5 + Math.max(0, depth) * 9.5;
          const y = solo && number1 ? 303 : 240 + top * 10 + Math.max(0, depth) * 10;
          const rot = Math.max(-10, Math.min(10, dx / 20));
          const pos = out
            ? `translate(${x + gone[n] * 640}px, ${y}px) rotate(${gone[n] * 10}deg)`
            : `translate(${x + (isTop ? dx : 0)}px, ${y}px) rotate(${isTop ? rot : 0}deg)`;
          const skin = number1 ? 'one' : rank === 4 ? 'gold' : 'cool';
          return (
            <div key={c.name} className={`tc-pos ${out ? 'gone' : ''} ${depth > 0 ? 'behind' : ''}`}
              style={{ transform: pos, zIndex: 20 - n, transition: isTop && dx ? 'none' : undefined }}
              {...(isTop && dealt ? drag : {})}>
              <div className={`tc-flip ${isTop && flipped ? 'flipped' : ''} ${number1 && phase === 'reveal' ? 'spin' : ''}`}>
                <div ref={isTop ? topRef : undefined}
                  className={`tc ${skin} ${number1 && !holo ? 'sealed' : ''} ${number1 && holo ? 'holo' : ''}`}
                  style={{ '--tab': rank === 4 ? GOLD_TAB : COOL_TAB } as CSSProperties}>
                  <Front c={c} rank={rank} />
                  <Back c={c} rank={rank} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {(phase === 'pack' || phase === 'torn' || phase === 'cards') && (
        <div className="pack" onPointerDown={rip} onPointerUp={e => e.stopPropagation()}>
          <div className="pack-glow" />
          <div className="pack-strip foil" />
          <div className="pack-body foil">
            <div className="pack-title cond">{title.map(l => <span key={l}>{l}</span>)}</div>
            <div className="pack-side"><span className="disc"><Mark /></span><span className="wm cond"><b>{year}</b>IN CODE</span></div>
            <div className="pack-line wide black"><span>Trading card pack</span><span>#1-{cards.length}</span></div>
          </div>
        </div>
      )}
      {phase === 'pack' && <p className="center packhint">Tap or swipe to rip it open<br />*krrrk*</p>}
      {(phase === 'cards' || phase === 'done') && (
        <p key={phase} className="center cardhint">
          Tap to flip<br />{phase === 'done' ? 'Move over the card to catch the light' : 'Swipe the card away for the next one'}
        </p>
      )}
      {phase === 'done' && STARS.map(([x, y, w], n) => <Star key={n} x={x} y={y} w={w} delay={w > 40 ? 380 + n * 90 : n * 60} />)}
    </div>
    </Year>
  );
}

