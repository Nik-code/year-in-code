import { useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { Bands, coverArt, smooth, type Colourway, type Field, type Form } from './Bands';
import type { Ink } from './Shell';
import { StatusBadge, type Glyph } from './Badge';

// The screen templates from DESIGN.md section 10. Every template is a slot list plus a timeline
// that starts when the page lands; timing lives in CSS delays so a remount replays it.

const d = (ms: number) => ({ '--d': `${ms}ms` }) as CSSProperties;
const i = (n: number) => ({ '--i': n }) as CSSProperties;
export const fmt = (n: number) => Math.round(n).toLocaleString('en-US');

// ---------- small parts ----------

interface CoverProps { name: string; tag?: string; cw: Colourway; size?: number; style?: CSSProperties }
export function Cover({ name, tag, cw, size, style }: CoverProps) {
  // size the label so the longest word fits the cover instead of breaking mid-word
  const longest = Math.max(...name.split(/[\s-]+/).map(w => w.length));
  const label = { fontSize: `${Math.min(13, 84 / (longest * 1.04)).toFixed(1)}cqw` };
  return (
    <div className="cover" style={{ width: size, height: size, backgroundImage: `url(${coverArt(name, cw)})`, ...style }}>
      {tag && <em>{tag}</em>}
      <span className="wide" style={label}>{name}</span>
    </div>
  );
}

/** Odometer roll: new characters come up from below, left to right, in one step. */
export function Odo({ text, at }: { text: string; at: number }) {
  return (
    <div className="odo wide num" style={{ '--o': `${at}ms` } as CSSProperties} aria-label={text}>
      {[...text].map((ch, n) => <span key={n} style={i(n)} aria-hidden="true">{ch}</span>)}
    </div>
  );
}

function useTween(target: number, seconds: number, delay = 0.25) {
  const [v, setV] = useState(0);
  useEffect(() => {
    const t0 = performance.now() + delay * 1000;
    let raf = 0;
    // ease-in-out with a long tail, close to cubic-bezier(0.45, 0, 0.2, 1)
    const ease = (x: number) => (x < 0.35 ? 2.6 * x * x : 1 - Math.pow(1 - x, 3.2) * 0.98);
    const tick = (now: number) => {
      const x = Math.min(1, Math.max(0, (now - t0) / (seconds * 1000)));
      setV(x >= 1 ? target : target * Math.min(1, ease(x)));
      if (x < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, seconds, delay]);
  return v;
}

/** Milestones a tiered count lands on before the real value. */
export function tiers(target: number): number[] {
  return [...[500, 2000, 10000, 50000, 250000, 1e6, 1e7, 1e8, 1e9].filter(m => m < target * 0.8).slice(-3), target];
}
const TIER = 1.25, HOLD = 0.25;
export const tieredSeconds = (target: number) => 0.3 + tiers(target).length * (TIER + HOLD);

function useTiered(target: number) {
  const steps = useMemo(() => tiers(target), [target]);
  const [state, setState] = useState({ v: 0, tier: 0, done: false });
  useEffect(() => {
    const t0 = performance.now() + 300;
    let raf = 0;
    const tick = (now: number) => {
      const t = Math.max(0, (now - t0) / 1000);
      const k = Math.min(steps.length - 1, Math.floor(t / (TIER + HOLD)));
      const x = Math.min(1, (t - k * (TIER + HOLD)) / TIER);
      const from = k === 0 ? 0 : steps[k - 1];
      const done = t >= steps.length * (TIER + HOLD) - HOLD;
      setState({ v: done ? target : from + (steps[k] - from) * (1 - Math.pow(1 - x, 3)), tier: k, done });
      if (!done) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [steps, target]);
  return state;
}

function useDrag(onFling: (dir: number) => void, onTap?: () => void) {
  const [dx, setDx] = useState(0);
  const from = useRef<number | null>(null);
  const moved = useRef(false);
  return {
    dx,
    handlers: {
      onPointerDown: (e: React.PointerEvent) => {
        e.stopPropagation(); from.current = e.clientX; moved.current = false;
        e.currentTarget.setPointerCapture(e.pointerId);
      },
      onPointerMove: (e: React.PointerEvent) => {
        if (from.current === null) return;
        const x = e.clientX - from.current;
        if (Math.abs(x) > 6) moved.current = true;
        setDx(x);
      },
      onPointerUp: (e: React.PointerEvent) => {
        e.stopPropagation();
        if (from.current === null) return;
        const x = e.clientX - from.current;
        from.current = null; setDx(0);
        if (Math.abs(x) > 60) onFling(Math.sign(x)); else if (!moved.current) onTap?.();
      },
    },
  };
}

interface Art { form: Form | Field; cw: Colourway; level?: number; freezeAt?: number }

// ---------- T1 Statement ----------

interface StatementProps { art: Art; headline: ReactNode; aside?: ReactNode; tabs?: { label: string; on?: boolean }[]; lockup?: boolean }
export function Statement({ art, headline, aside, tabs, lockup }: StatementProps) {
  return (
    <div className={`t1 ${tabs ? 'tm' : ''}`}>
      <Bands {...art} />
      {tabs && <div className="tabs rise-s">{tabs.map(t => <span key={t.label} className={t.on ? 'on' : ''}>{t.label}</span>)}</div>}
      <div className="center copy" style={{ top: 462 }}>
        <h1 className={`wide rise ${lockup ? 'lockup black' : 'headline'}`}>{headline}</h1>
        {aside && <p className="aside fade">{aside}</p>}
      </div>
    </div>
  );
}

// ---------- T2 Big number ----------

interface BigNumberProps {
  art: Art;
  kicker?: ReactNode;
  value?: number;
  /** A fixed string in place of a counted value, rolled in like an odometer. */
  text?: string;
  mode?: 'single' | 'tiered';
  size?: 'giant' | 'big' | 'mid';
  label?: ReactNode;
  para?: ReactNode;
  /** Praise words, one per tier, and the ink each tier takes. */
  words?: string[];
  inks?: Ink[];
  suffix?: string;
}
export function BigNumber({ art, kicker, value = 0, text, mode = 'single', size = 'big', label, para, words, inks, suffix = '' }: BigNumberProps) {
  const single = useTween(mode === 'single' && !text ? value : 0, 1.73);
  const tiered = useTiered(mode === 'tiered' ? value : 0);
  const shown = mode === 'tiered' ? tiered.v : single;
  const tier = mode === 'tiered' ? tiered.tier : 0;
  const ink = inks?.[Math.min(tier, inks.length - 1)];
  // fit the numeral to the 392 pt column: a wide digit is about 1.05 em, punctuation about 0.4
  const final = text ?? `${fmt(value)}${suffix}`;
  const units = [...final].reduce((n, ch) => n + (/[0-9A-Za-z]/.test(ch) ? 1.05 : 0.42), 0);
  const fontSize = Math.min(size === 'giant' ? 210 : 104, Math.floor(380 / units));
  const style = ink ? ({ '--ink': `var(--${ink})`, color: 'var(--ink)', transition: 'color 400ms linear' } as CSSProperties) : undefined;
  return (
    <div className="t2" style={style}>
      <Bands {...art} />
      <div className="center kick kicker">
        {words
          ? words.map((w, n) => <span key={w} className="word wide" style={{ opacity: n === Math.min(tier, words.length - 1) ? 1 : 0 }}>{w}</span>)
          : <span className="rise-s" style={{ display: 'block' }}>{kicker}</span>}
      </div>
      <div className={`center numeral wide black num ${size}`} style={{ fontSize }}>
        {text ? <Odo text={text} at={350} /> : <>{fmt(shown)}{suffix}</>}
      </div>
      {label && <p className="center label kicker rise-s" style={d(200)}>{label}</p>}
      {para && <p className="center para body fade" style={d(mode === 'tiered' ? tieredSeconds(value) * 780 : 1500)}>{para}</p>}
    </div>
  );
}

// ---------- T3 Live count ----------

interface LiveCountProps { cw: Colourway; values: number[]; line1: ReactNode; line2: ReactNode }
export function LiveCount({ cw, values, line1, line2 }: LiveCountProps) {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (n >= values.length - 1) return;
    const id = setTimeout(() => setN(n + 1), n === 0 ? 1500 : 700);   // hard swaps, no tween
    return () => clearTimeout(id);
  }, [n, values.length]);
  return (
    <div className="t3">
      <Bands form="arcs" cw={cw} />
      <div className="ghost"><Bands form="orb" cw={cw} /></div>
      <div className="center numeral wide black num rise">{fmt(values[n])}</div>
      <p className="center l1 kicker fade">{line1}</p>
      <p className="center l2 body fade">{line2}</p>
    </div>
  );
}

// ---------- T4 Ranked list ----------

export interface RowItem { name: string; value: string; hint?: string }
export function RankedRows({ art, title, items }: { art: Art; title: ReactNode; items: RowItem[] }) {
  return (
    <div className="t4">
      <Bands {...art} />
      <h2 className="center title wide headline rise">{title}</h2>
      <div className="rows">
        {items.map((it, n) => (
          <div key={it.name} className={`row ${n === 0 ? 'active' : ''}`} style={i(n)}>
            <span className="rank num">{n + 1}</span>
            <span className="name wide black">{it.name}</span>
            <span className="val num">{it.value}</span>
            {n === 0 && it.hint && <span className="hint">{it.hint}</span>}
          </div>
        ))}
      </div>
    </div>
  );
}

export interface CoverItem { name: string; sub: string; tag?: string; cw: Colourway }
export function RankedCovers({ art, title, items }: { art: Art; title: ReactNode; items: CoverItem[] }) {
  const sizes = [135, 121.5, 108, 94.5, 81];
  return (
    <div className="t4">
      <Bands {...art} />
      <h2 className="center title wide headline rise" style={{ top: 140 }}>{title}</h2>
      <div className="taper">
        {items.slice(0, 5).map((it, n) => (
          <div key={it.name} className="trow" style={i(n)}>
            <span className="rank num">{n + 1}</span>
            <Cover name={it.name} tag={it.tag} cw={it.cw} size={sizes[n]} />
            <div className="meta"><div className="t wide">{it.name}</div><div className="s">{it.sub}</div></div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ---------- T6 Countdown reveal ----------

interface CountdownProps { pool: CoverItem[]; rank: string; item: CoverItem; stat: ReactNode; cw: Colourway }
export function Countdown({ pool, rank, item, stat, cw }: CountdownProps) {
  const [reveal, setReveal] = useState(false);
  const cells = useRef<(HTMLDivElement | null)[]>([]);
  const COLS = 5, ROWS = 9, WC = 2, WR = 4;
  const grid = useMemo(() => Array.from({ length: COLS * ROWS }, (_, n) =>
    n === WR * COLS + WC ? item : pool[(n * 7 + 3) % pool.length]), [pool, item]);

  useEffect(() => {
    const t0 = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const t = (now - t0) / 1000;
      const settle = smooth(1.0, 1.7, t), zoom = smooth(2.25, 2.55, t);
      const wx = 2 + 1.7 * Math.sin(t * 4.1 + 1), wy = 4 + 2.8 * Math.sin(t * 2.7 + 0.4);
      const lx = wx + (WC - wx) * settle, ly = wy + (WR - wy) * settle;
      cells.current.forEach((el, n) => {
        if (!el) return;
        const c = n % COLS, r = Math.floor(n / COLS), win = c === WC && r === WR;
        const k = Math.exp(-(Math.pow(c - lx, 2) + Math.pow(r - ly, 2)) / 1.1);
        const size = win ? 27 + (92 - 27) * k + (214 - 92) * settle + (430 - 214) * zoom * zoom
                         : 27 + (92 - 27) * k * (1 - settle * 0.8);
        el.style.transform = `scale(${size / 90})`;
        el.style.opacity = String(win ? (0.3 + 0.7 * Math.max(k, settle)) * (1 - zoom) : (0.3 + 0.7 * k) * (1 - 0.55 * settle) * (1 - zoom));
        el.style.zIndex = win ? '3' : k > 0.25 ? '2' : '1';
      });
      if (t < 2.6) raf = requestAnimationFrame(tick); else setReveal(true);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <div className="t6">
      {!reveal && (
        <div className="cloud" style={{ top: 73 }}>
          {grid.map((it, n) => (
            <div key={n} className="cell">
              <div ref={el => { cells.current[n] = el; }} style={{ transform: 'scale(.3)', opacity: 0.3 }}>
                <Cover name={it.name} tag={it.tag} cw={it.cw} size={90} />
              </div>
            </div>
          ))}
        </div>
      )}
      {reveal && (
        <>
          <Bands form="spot" cw={cw} />
          <div className="stack">
            <div className="kicker rise-s" style={d(0)}>{rank}</div>
            <div className="title wide black rise-s" style={d(40)}>{item.name}</div>
            <div className="body rise-s" style={d(100)}>{item.sub}</div>
          </div>
          <div className="big fade" style={d(0)}><Cover name={item.name} tag={item.tag} cw={item.cw} size={320} /></div>
          <p className="stat body rise-s" style={d(800)}>{stat}</p>
        </>
      )}
    </div>
  );
}

// ---------- T7 and T8: a dated statement with a chip ----------

interface DatedProps { art: Art; kicker: ReactNode; headline: ReactNode; value: string; chip: { cover: CoverItem; title: string; sub: string }; note?: ReactNode }
export function Dated({ art, kicker, headline, value, chip, note }: DatedProps) {
  return (
    <div className="t7">
      <Bands {...art} />
      <p className="center l kicker rise" style={{ top: 362, ...d(100) }}>{kicker}</p>
      <h2 className="center l wide rise" style={{ top: 392, fontSize: 30, lineHeight: '38px', ...d(180) }}>{headline}</h2>
      <div className="center l" style={{ top: 432 }}><Odo text={value} at={700} /></div>
      <div className="chipcard fade" style={{ top: 520, ...d(1500) }}>
        <Cover name={chip.cover.name} cw={chip.cover.cw} size={40} />
        <div><div className="t wide">{chip.title}</div><div className="s">{chip.sub}</div></div>
      </div>
      {note && <p className="center l body fade" style={{ top: 630, padding: '0 20px', ...d(2100) }}>{note}</p>}
    </div>
  );
}

// ---------- T9 Hero object ----------

export function Hero({ kicker, title, para, ring, glyph }: { kicker: ReactNode; title: ReactNode; para: ReactNode; ring: string; glyph?: Glyph }) {
  return (
    <div className="t9">
      <Bands form="corners" cw="cw1" />
      <div className="halo2" />
      <div className="obj"><div className="floaty"><StatusBadge ring={ring} glyph={glyph} /></div></div>
      <p className="center kick kicker rise-s">{kicker}</p>
      <h2 className="center title wide black rise-s">{title}</h2>
      <p className="center para body fade">{para}</p>
    </div>
  );
}

// ---------- T12 Crate ----------

export interface SleeveItem { name: string; tag: string; cw: Colourway; label: string; title: string; who: string; stat: string }
export function Crate({ items }: { items: SleeveItem[] }) {
  const [turn, setTurn] = useState(0);
  const [fling, setFling] = useState<{ n: number; dir: number } | null>(null);
  const drag = useDrag(dir => {
    setFling({ n: turn % items.length, dir });
    setTimeout(() => { setTurn(t => t + 1); setFling(null); }, 220);
  });
  const front = turn % items.length;
  const item = items[front];
  return (
    <div className="t12">
      <Bands form="glows" cw="cw1" level={0.8} />
      <div className="crate">
        {items.map((s, n) => {
          const depth = (n - front + items.length) % items.length;
          if (depth > 4) return null;
          const out = fling?.n === n;
          const rot = Math.max(-10, Math.min(10, drag.dx / 20));
          const jitter = ((n * 37) % 5 - 2) * 0.6;
          const transform = out
            ? `translateX(${fling.dir * 560}px) rotate(${fling.dir * 10}deg)`
            : depth === 0
              ? `translateX(${drag.dx}px) rotate(${rot}deg)`
              : `translate(${depth * 8}px, ${-depth * 9}px) rotate(${jitter}deg)`;
          return (
            <div key={s.name} className={`sleeve ${turn === 0 ? 'in' : ''} ${out ? 'gone' : ''}`}
              style={{ transform, zIndex: 10 - depth, '--z': depth, transition: depth === 0 && drag.dx ? 'none' : undefined } as CSSProperties}
              {...(depth === 0 ? drag.handlers : {})}>
              <Cover name={s.name} tag={s.tag} cw={s.cw} />
            </div>
          );
        })}
      </div>
      <div key={front} className="block">
        <div className="label">{item.label}</div>
        <div className="title wide">{item.title}</div>
        <div className="who">{item.who}</div>
        <div className="stat">{item.stat}</div>
        <div className="more">Swipe the sleeve for the next one · {front + 1} of {items.length}</div>
      </div>
    </div>
  );
}

// ---------- Year map: the year as a height field, with a fact grid ----------

interface YearMapProps { cw: Colourway; weekly: number[]; kicker: ReactNode; title: ReactNode; facts: [string, string][] }
export function YearMap({ cw, weekly, kicker, title, facts }: YearMapProps) {
  const field = useMemo<Field>(() => {
    const max = Math.max(...weekly, 1);
    const h = weekly.map(v => Math.sqrt(v / max));
    return (dx, dy, t) => {
      const x = ((dx + 190) / 380) * (h.length - 1);
      if (x < -1.5 || x > h.length + 0.5) return 0;
      const a = Math.max(0, Math.min(h.length - 1, Math.floor(x))), b = Math.min(h.length - 1, a + 1);
      const f = Math.max(0, Math.min(1, x - a));
      const v = h[a] + (h[b] - h[a]) * f * f * (3 - 2 * f);
      const edge = smooth(-1.5, 0.5, x) * (1 - smooth(h.length - 1.5, h.length + 0.5, x));
      const spread = 16 + 92 * v;
      return Math.pow(v, 0.8) * Math.exp(-Math.pow((dy + 88) / spread, 2)) * edge * smooth(0, 1.3, t - (a / h.length) * 0.8);
    };
  }, [weekly]);
  return (
    <div className="map">
      <Bands form={field} cw={cw} />
      <p className="center kick kicker rise-s">{kicker}</p>
      <h2 className="center title wide rise-s">{title}</h2>
      <div className="months fade">{['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'].map((m, n) => <span key={n}>{m}</span>)}</div>
      <div className="facts fade">{facts.map(([k, v]) => <div key={k}><small>{k}</small><strong className="wide">{v}</strong></div>)}</div>
    </div>
  );
}

// ---------- Split bars: two tools across the months ----------

interface SplitProps { art: Art; title: ReactNode; months: string[]; a: number[]; b: number[]; aName: string; bName: string; para: ReactNode }
export function Split({ art, title, months, a, b, aName, bName, para }: SplitProps) {
  const max = Math.max(...a.map((v, n) => v + b[n]), 1);
  return (
    <div className="split">
      <Bands {...art} />
      <h2 className="center title wide headline rise">{title}</h2>
      <div className="chart">
        {months.map((m, n) => (
          <div key={m + n} className="col">
            {b[n] > 0 && <i className="b" style={{ height: `${(b[n] / max) * 88}%`, ...i(n) }} />}
            {a[n] > 0 && <i className="a" style={{ height: `${(a[n] / max) * 88}%`, ...i(n) }} />}
            <span>{m}</span>
          </div>
        ))}
      </div>
      <p className="center legend fade"><i />{aName}{bName && <><i className="b" />{bName}</>}</p>
      <p className="center para body fade">{para}</p>
    </div>
  );
}

// ---------- T14 Share cards ----------

export interface PosterData {
  ink: Ink; cw: Colourway; cover: CoverItem;
  listA: { label: string; rows: string[] }; listB: { label: string; rows: string[] };
  statA: [string, string]; statB: [string, string];
}
const Mark = () => <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7l5 5-5 5M13 17h6" /></svg>;
export function ShareCards({ title, posters, foot }: { title: ReactNode; posters: PosterData[]; foot: string }) {
  const [n, setN] = useState(0);
  const drag = useDrag(dir => setN(v => Math.max(0, Math.min(posters.length - 1, v - dir))), () => setN(v => (v + 1) % posters.length));
  return (
    <div className="t14">
      <Bands form="corners" cw={posters[n].cw} />
      <h2 className="center title wide fade">{title}</h2>
      <div className="rail" style={{ transform: `translateX(${-n * 339 + drag.dx}px)`, transition: drag.dx ? 'none' : undefined }} {...drag.handlers}>
        {posters.map(p => (
          <article key={p.ink} className="poster" style={{ '--ink': `var(--${p.ink})` } as CSSProperties}>
            <div className="head" style={{ backgroundImage: `url(${coverArt(`head-${p.ink}`, p.cw)})` }} />
            <div className="photo"><Cover name={p.cover.name} tag={p.cover.tag} cw={p.cover.cw} size={188} /></div>
            <div className="cols">
              {[p.listA, p.listB].map(l => (
                <div key={l.label}><small>{l.label}</small>
                  <ol>{l.rows.slice(0, 5).map((r, k) => <li key={r}><i>{k + 1}</i>{r}</li>)}</ol></div>
              ))}
              {[p.statA, p.statB].map(([k, v]) => <div key={k}><small>{k}</small><strong>{v}</strong></div>)}
            </div>
            <div className="foot"><i><Mark /></i><span>{foot}</span></div>
          </article>
        ))}
      </div>
      <div className="dots">{posters.map((p, k) => <i key={p.ink} className={k === n ? 'on' : ''} />)}</div>
    </div>
  );
}

// ---------- T15 Call to action ----------

export function Cta({ art, title, body, button, onClick }: { art: Art; title: ReactNode; body: ReactNode; button: string; onClick: () => void }) {
  return (
    <div className="t15">
      <Bands {...art} />
      <div className="center copy">
        <h2 className="title wide black rise">{title}</h2>
        <p className="aside fade">{body}</p>
        <button className="cta" onClick={onClick}>{button}</button>
      </div>
    </div>
  );
}

// ---------- T16 Loader and splash ----------

export function Loader({ year, sub, hint, onStart }: { year: string; sub: string; hint: string; onStart: () => void }) {
  const [pct, setPct] = useState(0);
  const [stage, setStage] = useState<'load' | 'out' | 'splash'>('load');
  useEffect(() => {
    // progress arrives in uneven lumps: hard cuts, no tween
    const steps: [number, number][] = [[4, 180], [11, 330], [23, 520], [26, 700], [41, 900], [58, 1080], [64, 1300], [83, 1520], [96, 1700], [100, 1880]];
    const ids = steps.map(([v, at]) => setTimeout(() => setPct(v), at));
    ids.push(setTimeout(() => setStage('out'), 1880 + 550), setTimeout(() => setStage('splash'), 1880 + 550 + 600));
    return () => ids.forEach(clearTimeout);
  }, []);
  return (
    <div className="t16" onClick={stage === 'splash' ? onStart : undefined}>
      {stage !== 'splash' && <div className={`center pct wide black num ${stage === 'out' ? 'out' : ''}`}>{pct}%</div>}
      {stage === 'splash' && (
        <>
          <Bands form="orb" cw="cw1" />
          <div className="center lock"><div className="y wide black">{year}</div><div className="s wide">{sub}</div></div>
          <p className="center start fade">{hint}</p>
        </>
      )}
    </div>
  );
}

export type { ReactNode };
