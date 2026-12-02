import { useMemo, type ReactNode } from 'react';

// The builder-status object: a struck seal in dark iridescent chrome, drawn entirely in SVG.
// The form is lit by feSpecularLighting on a blurred copy of its own alpha, and the highlights are
// used as a window onto a rainbow gradient, so colour appears only where light catches the metal.

const RAINBOW = ['#ff2a6d', '#ff8a3d', '#f3e36b', '#5fe0b0', '#46c0d7', '#4c9df3', '#9b6bff', '#ff2a6d'];

function rosette(lobes: number, r: number, depth: number) {
  const pts: string[] = [];
  for (let k = 0; k <= 240; k++) {
    const a = (k / 240) * Math.PI * 2;
    const rr = r + depth * Math.cos(a * lobes);
    pts.push(`${(rr * Math.cos(a)).toFixed(2)} ${(rr * Math.sin(a)).toFixed(2)}`);
  }
  return `M${pts.join('L')}Z`;
}
const STAR = 'M0-10C.6-2.6 1.6-.9 7 0 1.6.9.6 2.6 0 10-.6 2.6-1.6.9-7 0-1.6-.9-.6-2.6 0-10Z';

export type Glyph = 'moon' | 'sun' | 'bolt' | 'flame' | 'orbit' | 'gem';

// Each emblem is a mask: white is metal, black is cut away. The mask is filled with dark metal,
// then with the lit rainbow, so any silhouette drawn here comes out as chrome.
const RAYS = Array.from({ length: 12 }, (_, n) => n * 30);
const GLYPHS: Record<Glyph, ReactNode> = {
  moon: <><circle cx="-8" cy="2" r="50" fill="#fff" /><circle cx="16" cy="-14" r="43" fill="#000" /></>,
  sun: <>
    <circle cy="2" r="25" fill="#fff" />
    {RAYS.map(a => <rect key={a} x="-4.5" y="-54" width="9" height="17" rx="4.5" fill="#fff" transform={`rotate(${a} 0 2)`} />)}
  </>,
  bolt: <path d="M12-56L-32 8H-5L-16 58 34-12H6Z" fill="#fff" stroke="#fff" strokeWidth="5" strokeLinejoin="round" />,
  flame: <>
    <path d="M2-58C8-36 36-22 36 14A36 36 0 0 1-36 14C-36-6-22-14-19-32-9-24-6-14-4-7 3-22 6-40 2-58Z" fill="#fff" />
    <path d="M0 46A17 17 0 0 1-17 29C-17 14-1 9 0-6 7 9 17 14 17 29A17 17 0 0 1 0 46Z" fill="#000" />
  </>,
  orbit: <>
    <ellipse rx="54" ry="20" fill="none" stroke="#fff" strokeWidth="7" transform="rotate(-32)" />
    <ellipse rx="54" ry="20" fill="none" stroke="#fff" strokeWidth="7" transform="rotate(32)" />
    <circle r="19" fill="#000" /><circle r="13" fill="#fff" />
    <circle cx="46" cy="-29" r="7" fill="#fff" /><circle cx="-46" cy="-29" r="5" fill="#fff" />
  </>,
  gem: <>
    <path d="M-40-18L-22-44H22L40-18 0 50Z" fill="#fff" stroke="#fff" strokeWidth="4" strokeLinejoin="round" />
    <path d="M-40-18H40M-13-18L0 50 13-18M-22-44L-13-18 0-44 13-18 22-44" fill="none" stroke="#000" strokeWidth="3" strokeLinejoin="round" />
  </>,
};

export function StatusBadge({ ring, glyph = 'moon' }: { ring: string; glyph?: Glyph }) {
  const seal = useMemo(() => rosette(16, 111, 4.2), []);
  return (
    <svg className="badge-svg" viewBox="-130 -130 260 260" role="img" aria-label={ring}>
      <defs>
        <linearGradient id="bg-rainbow" gradientUnits="userSpaceOnUse" x1="-120" y1="-90" x2="120" y2="90">
          {RAINBOW.map((c, n) => <stop key={n} offset={n / (RAINBOW.length - 1)} stopColor={c} />)}
          <animateTransform attributeName="gradientTransform" type="rotate" values="0;360" dur="16s" repeatCount="indefinite" />
        </linearGradient>
        <linearGradient id="bg-rainbow2" gradientUnits="userSpaceOnUse" x1="-60" y1="60" x2="60" y2="-60" spreadMethod="reflect">
          {RAINBOW.map((c, n) => <stop key={n} offset={n / (RAINBOW.length - 1)} stopColor={c} />)}
          <animateTransform attributeName="gradientTransform" type="rotate" values="360;0" dur="11s" repeatCount="indefinite" />
        </linearGradient>
        <radialGradient id="bg-metal" cx="38%" cy="30%" r="80%">
          <stop offset="0" stopColor="#3a2f55" /><stop offset=".45" stopColor="#15101f" /><stop offset="1" stopColor="#050308" />
        </radialGradient>
        <radialGradient id="bg-well" cx="50%" cy="42%" r="62%">
          <stop offset="0" stopColor="#0a0710" /><stop offset=".8" stopColor="#06040b" /><stop offset="1" stopColor="#1b1430" />
        </radialGradient>
        <linearGradient id="bg-rim" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#ffd0e4" /><stop offset=".5" stopColor="#ff5f9a" /><stop offset="1" stopColor="#7b5cff" />
        </linearGradient>

        {/* light on the body: broad sheen plus a sharp bevel */}
        <filter id="bg-lit" x="-20%" y="-20%" width="140%" height="140%" colorInterpolationFilters="sRGB">
          <feGaussianBlur in="SourceAlpha" stdDeviation="3.2" result="bump" />
          <feSpecularLighting in="bump" surfaceScale="7" specularConstant="1.9" specularExponent="9" lightingColor="#fff" result="spec">
            <fePointLight x="-70" y="-120" z="70">
              <animate attributeName="x" values="-90;80;-90" dur="7s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" />
              <animate attributeName="y" values="-120;-60;-120" dur="9s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" />
            </fePointLight>
          </feSpecularLighting>
          <feComposite in="SourceGraphic" in2="spec" operator="in" />
        </filter>
        {/* a second, dimmer light from below right so the far side of the metal is not dead */}
        <filter id="bg-lit2" x="-20%" y="-20%" width="140%" height="140%" colorInterpolationFilters="sRGB">
          <feGaussianBlur in="SourceAlpha" stdDeviation="3.2" result="bump" />
          <feSpecularLighting in="bump" surfaceScale="7" specularConstant="1.1" specularExponent="7" lightingColor="#fff" result="spec">
            <fePointLight x="100" y="120" z="60">
              <animate attributeName="x" values="110;-60;110" dur="9s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" />
            </fePointLight>
          </feSpecularLighting>
          <feComposite in="SourceGraphic" in2="spec" operator="in" />
        </filter>
        {/* the emblem: taller relief, tighter and brighter highlights */}
        <filter id="bg-emblem" x="-30%" y="-30%" width="160%" height="160%" colorInterpolationFilters="sRGB">
          <feGaussianBlur in="SourceAlpha" stdDeviation="2.2" result="bump" />
          <feSpecularLighting in="bump" surfaceScale="9" specularConstant="1.9" specularExponent="11" lightingColor="#fff" result="spec">
            <fePointLight x="60" y="-110" z="60">
              <animate attributeName="x" values="70;-70;70" dur="7s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" />
            </fePointLight>
          </feSpecularLighting>
          <feComposite in="SourceGraphic" in2="spec" operator="in" result="lit" />
          <feGaussianBlur in="lit" stdDeviation="5" result="bloom" />
          <feMerge><feMergeNode in="bloom" /><feMergeNode in="lit" /></feMerge>
        </filter>
        <filter id="bg-glow" x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="4" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <filter id="bg-inset" x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur in="SourceAlpha" stdDeviation="7" result="b" />
          <feComposite in="SourceAlpha" in2="b" operator="out" result="edge" />
          <feFlood floodColor="#000" floodOpacity=".9" /><feComposite in2="edge" operator="in" />
          <feComposite in2="SourceAlpha" operator="in" result="shadow" />
          <feMerge><feMergeNode in="SourceGraphic" /><feMergeNode in="shadow" /></feMerge>
        </filter>
        <mask id="bg-glyph">
          <rect x="-130" y="-130" width="260" height="260" fill="#000" />
          {GLYPHS[glyph]}
        </mask>
        <path id="bg-ringpath" d="M0 92A92 92 0 1 1 .01 92" />
      </defs>

      {/* body */}
      <path d={seal} fill="url(#bg-metal)" />
      <path d={seal} fill="url(#bg-rainbow2)" filter="url(#bg-lit2)" opacity=".7" />
      <path d={seal} fill="url(#bg-rainbow)" filter="url(#bg-lit)" />
      <path d={seal} fill="none" stroke="url(#bg-rim)" strokeWidth="1.3" opacity=".9" />

      {/* raised ring that carries the lettering */}
      <circle r="100" fill="none" stroke="#000" strokeOpacity=".55" strokeWidth="1" />
      <text className="badge-ring" fill="#f1eaff" fillOpacity=".86">
        <textPath href="#bg-ringpath" startOffset="0" textLength="574" lengthAdjust="spacing">{ring}</textPath>
      </text>

      {/* the well */}
      <circle r="79" fill="url(#bg-well)" filter="url(#bg-inset)" />
      <circle r="79" fill="none" stroke="url(#bg-rainbow2)" strokeWidth="2.2" filter="url(#bg-lit)" />
      <circle r="79" fill="none" stroke="url(#bg-rim)" strokeWidth=".8" opacity=".65" />

      {/* emblem: chrome cut from the glyph mask. The night badge keeps a prompt in the bay of the moon. */}
      <g mask="url(#bg-glyph)">
        <rect x="-70" y="-70" width="140" height="140" fill="#1a1230" />
      </g>
      <g filter="url(#bg-emblem)">
        <g mask="url(#bg-glyph)"><rect x="-70" y="-70" width="140" height="140" fill="url(#bg-rainbow2)" /></g>
      </g>
      {glyph === 'moon' && (
        <>
          <g mask="url(#bg-glyph)">
            <circle cx="-8" cy="2" r="49.3" fill="none" stroke="#ffc2dc" strokeWidth="1.2" opacity=".8" />
          </g>
          <g filter="url(#bg-glow)" fill="none" stroke="#ff6aa6" strokeWidth="6.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M2 -8l15 11-15 11" /><path d="M24 17h17" className="badge-caret" />
          </g>
        </>
      )}
      <g fill="#fdf3ff" filter="url(#bg-glow)">
        <path d={STAR} transform="translate(40 -42) scale(1.25)" />
        <path d={STAR} transform="translate(56 -14) scale(.62)" className="badge-tw" />
        <path d={STAR} transform="translate(20 -56) scale(.5)" className="badge-tw2" />
      </g>
    </svg>
  );
}
