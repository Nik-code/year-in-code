import { useCallback, useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';

export type Ink = 'lavender' | 'lime' | 'coral' | 'mint' | 'teal';

export interface Page {
  id: string;
  ink: Ink;
  /** Seconds the progress bar runs: the length of the entrance. 0 hides the bar and the controls. */
  bar: number;
  render: (api: { next: () => void }) => ReactNode;
  /** Text for the pill that replaces the centre mark, as [bold, regular]. */
  now?: [string, string];
  /** A line copied to the clipboard by the share pill. Only on stories with a payoff. */
  share?: string;
  badge?: [string, string];
  /** Move on by itself this many seconds after landing. */
  auto?: number;
}

const W = 440, H = 956;

const Glyph = () => (
  <svg className="glyph" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7l5 5-5 5M13 17h6" /></svg>
);

export function Shell({ pages }: { pages: Page[] }) {
  // the address bar carries the story id, so a reload or a shared link lands on the same story
  const [index, setIndex] = useState(() => Math.max(0, pages.findIndex(p => p.id === location.hash.slice(1))));
  const [prev, setPrev] = useState<number | null>(null);
  const [nonce, setNonce] = useState(0);
  const [scale, setScale] = useState(1);
  const [copied, setCopied] = useState(false);
  const lock = useRef(0);
  const dir = prev === null || index >= prev ? 'next' : 'prev';

  useEffect(() => {
    const fit = () => setScale(Math.min(1, (innerHeight - 16) / H, innerWidth / W));
    fit();
    addEventListener('resize', fit);
    return () => removeEventListener('resize', fit);
  }, []);

  const go = useCallback((to: number) => {
    const now = performance.now();
    if (to < 0 || to >= pages.length || now < lock.current) return;
    lock.current = now + 320;
    setIndex(cur => { setPrev(cur); return to; });
    setCopied(false);
    setTimeout(() => setPrev(null), 280);
  }, [pages.length]);

  const next = useCallback(() => go(index + 1), [go, index]);
  const back = useCallback(() => go(index - 1), [go, index]);
  const replay = () => { setPrev(null); setNonce(n => n + 1); };

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (['ArrowDown', 'ArrowRight', ' ', 'Enter', 'PageDown'].includes(e.key)) { e.preventDefault(); next(); }
      if (['ArrowUp', 'ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); back(); }
      if (e.key === 'r') replay();
    };
    // one story per scroll gesture: a trackpad keeps sending events while it coasts, so a new
    // gesture only counts after the wheel has been quiet for a moment
    let lastWheel = 0;
    const wheel = (e: WheelEvent) => {
      const now = performance.now(), fresh = now - lastWheel > 180;
      lastWheel = now;
      if (fresh && Math.abs(e.deltaY) > 8) (e.deltaY > 0 ? next : back)();
    };
    addEventListener('keydown', key);
    addEventListener('wheel', wheel, { passive: true });
    return () => { removeEventListener('keydown', key); removeEventListener('wheel', wheel); };
  }, [next, back]);

  const page = pages[index];
  useEffect(() => { history.replaceState(null, '', `#${page.id}`); }, [page.id]);
  useEffect(() => {
    if (!page.auto) return;
    const id = setTimeout(next, page.auto * 1000);
    return () => clearTimeout(id);
  }, [page, next, nonce]);

  // Swipe up for the next story, down for the one before. Objects that take a drag stop the event.
  const start = useRef<{ x: number; y: number } | null>(null);
  const onDown = (e: React.PointerEvent) => { start.current = { x: e.clientX, y: e.clientY }; };
  const onUp = (e: React.PointerEvent) => {
    const s = start.current; start.current = null;
    if (!s) return;
    const dx = e.clientX - s.x, dy = e.clientY - s.y;
    if (Math.abs(dy) > 50 * scale && Math.abs(dy) > Math.abs(dx) * 1.2) (dy < 0 ? next : back)();
  };

  const share = async () => {
    if (!page.share) return;
    try { await navigator.clipboard.writeText(page.share); } catch { /* clipboard may be blocked */ }
    setCopied(true);
  };

  const ink = (p: Page) => ({ '--ink': `var(--${p.ink})` }) as CSSProperties;
  const key = `${page.id}:${nonce}`;

  return (
    <div className="viewport">
      <div className="stage-box" style={{ width: W * scale, height: H * scale }}>
        <main className="stage" style={{ transform: `scale(${scale})` }} onPointerDown={onDown} onPointerUp={onUp}>
          {prev !== null && prev !== index && (
            <section key={`out:${pages[prev].id}`} className={`page exit-${dir}`} style={ink(pages[prev])}>
              {pages[prev].render({ next })}
            </section>
          )}
          <section key={key} className={`page ${prev !== null ? `enter-${dir}` : ''}`} style={ink(page)}>
            {page.render({ next })}
          </section>

          <div className="grain" />

          <header className="chrome">
            <button className="chip back" onClick={back} disabled={index === 0} aria-label="Previous story">
              <svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg>
            </button>
            <div className={`now ${page.now ? 'pill' : 'mark'}`}>
              {page.now ? (
                <>
                  <span className="eq"><i /><i /><i /></span>
                  <span key={page.id} className="txt"><b>{page.now[0]}</b> · <span>{page.now[1]}</span></span>
                </>
              ) : <Glyph />}
            </div>
            <button className="chip replay" onClick={replay} aria-label="Replay this story">
              <svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 108-8H7M10 1L7 4l3 3" /></svg>
            </button>
          </header>

          {page.bar > 0 && (
            <footer key={`bottom:${key}`} className="bottom" style={{ '--bar': `${page.bar}s` } as CSSProperties}>
              <div className="bar"><i /></div>
              {index < pages.length - 1 && (
                <button className="next" onClick={next} aria-label="Next story">Next
                  <span className="btn"><svg viewBox="0 0 24 24"><path d="M12 5v14M6 13l6 6 6-6" /></svg></span>
                </button>
              )}
              {page.share && <button className="share" onClick={share}>{copied ? 'Copied' : 'Share this story'}</button>}
              {page.badge && <div className="badge"><span>{page.badge[0]}</span><span>{page.badge[1]}</span></div>}
            </footer>
          )}
        </main>
      </div>
    </div>
  );
}
