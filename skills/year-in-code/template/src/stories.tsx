import type { ReactNode } from 'react';
import { data, type StatusId } from './data';
import type { Colourway } from './Bands';
import type { Page } from './Shell';
import {
  BigNumber, Countdown, Crate, Cta, Dated, Hero, LiveCount, Loader, RankedCovers, RankedRows,
  ShareCards, Split, Statement, YearMap, fmt, tieredSeconds, type CoverItem, type PosterData,
} from './templates';
import { CardPack, type CardItem } from './cards';
import type { Glyph } from './Badge';

// The story map: which template, ink and band art each beat uses, and the copy.
// Voice: a fact about the reader, then a dry aside that undercuts it. Numbers are the only bold
// words, and they are exact. Change the copy freely; keep one ink per story.

const t = data.totals;
const Y = data.year;
const short = (n: number) => {
  for (const [cut, unit] of [[1e9, 'B'], [1e6, 'M'], [1e3, 'K']] as const) {
    if (n >= cut) return `${(n / cut).toFixed(n / cut < 100 ? 1 : 0).replace(/\.0$/, '')}${unit}`;
  }
  return String(n);
};
const plural = (n: number, word: string) => `${fmt(n)} ${word}${n === 1 ? '' : 's'}`;
const clip = (s: string, n: number) => (s.length > n ? `${s.slice(0, n - 1).trimEnd()}…` : s);
const MONTHS = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];
const LONG: Record<string, string> = {
  Jan: 'January', Feb: 'February', Mar: 'March', Apr: 'April', May: 'May', Jun: 'June',
  Jul: 'July', Aug: 'August', Sep: 'September', Oct: 'October', Nov: 'November', Dec: 'December',
};

// ---------- repos ----------
const CWS: Colourway[] = ['cw3', 'cw1', 'cw2'];
const covers: CoverItem[] = data.repos.map((r, n) => ({
  name: r.name, tag: r.lane || undefined, cw: CWS[n % 3],
  sub: [`${fmt(r.commits)} commits`, r.lane].filter(Boolean).join(' · '),
}));
const top = data.repos.slice(0, 5);
const perDay = (r: (typeof top)[number]) => Math.round(r.commits / Math.max(1, r.active_days));
const countdown = (rank: number, stat: ReactNode): Page => ({
  id: `repo-${rank + 1}`, ink: 'coral', bar: 4.1, now: [top[rank].name, `${fmt(top[rank].commits)} commits`],
  render: () => <Countdown pool={covers} rank={`#${rank + 1}`} cw="cw3" stat={stat}
    item={{ ...covers[rank], sub: [top[rank].lane, top[rank].language ?? 'mixed'].filter(Boolean).join(' · ') }} />,
});

// ---------- agents ----------
const ag = data.agents;
const agents = ag?.list ?? [];
const [a1, a2] = agents;
const models = (ag?.models ?? []).slice(0, 5);
const cards: CardItem[] = models.map((m, n) => {
  const power = Math.round(m.share * 10);
  return {
    name: m.name, tool: m.tool, cw: CWS[(n + 1) % 3], share: `${m.share}%`, tokens: fmt(m.output), power,
    back: [[m.count_label, fmt(m.count)], ['Cache read', short(m.cached)], ['Output rank', `#${n + 1}`], ['Output power', `${power}/1000`]],
    footer: ['Worked through', m.tool],
  };
});

// ---------- builder status ----------
const c = data.clock;
const STATUS: Record<StatusId, { title: string; ring: string; glyph: Glyph; para: ReactNode }> = {
  night: {
    title: 'Midnight Shipper', glyph: 'moon', ring: `MIDNIGHT SHIPPER · ${Y} IN CODE · AFTER HOURS ONLY · `,
    para: <><b>{c.night_share}%</b> of your commits landed between midnight and 5{' '}am
      {t.ai_coauthored ? <>, and <b>{fmt(t.ai_coauthored)}</b> carried an AI co-author. You direct. They type.</> : '. The sun was never consulted.'}</>,
  },
  dawn: {
    title: 'Dawn Patrol', glyph: 'sun', ring: `DAWN PATROL · ${Y} IN CODE · FIRST LIGHT, FIRST PUSH · `,
    para: <><b>{c.dawn_share}%</b> of your commits landed before 9{' '}am. The standup never stood a chance.</>,
  },
  weekend: {
    title: 'Weekend Warrior', glyph: 'bolt', ring: `WEEKEND WARRIOR · ${Y} IN CODE · NO DAYS OFF · `,
    para: <><b>{c.weekend_share}%</b> of your commits landed on a Saturday or a Sunday. Rest is a rumour.</>,
  },
  streak: {
    title: 'Streak Keeper', glyph: 'flame', ring: `STREAK KEEPER · ${Y} IN CODE · NEVER BROKE THE CHAIN · `,
    para: <><b>{data.heat.streak_days}</b> days in a row without a gap. The calendar noticed.</>,
  },
  agents: {
    title: 'Agent Wrangler', glyph: 'orbit', ring: `AGENT WRANGLER · ${Y} IN CODE · YOU DIRECT, THEY TYPE · `,
    para: <><b>{fmt(t.tool_calls ?? 0)}</b> tool calls ran under your name and <b>{fmt(t.ai_coauthored ?? 0)}</b> commits
      carried an AI co-author. You direct. They type.</>,
  },
  steady: {
    title: 'Steady Hand', glyph: 'gem', ring: `STEADY HAND · ${Y} IN CODE · NO DRAMA, JUST OUTPUT · `,
    para: <><b>{fmt(t.commits)}</b> commits across <b>{t.active_days}</b> active days. No drama, just output.</>,
  },
};
const status = STATUS[data.status.id] ?? STATUS.steady;

// ---------- share posters ----------
const langs = data.languages.rows.slice(0, 5);
const gh = data.github;
const posters: PosterData[] = [
  {
    ink: 'coral', cw: 'cw3', cover: covers[0] ?? { name: status.title, cw: 'cw3', sub: '' },
    listA: { label: 'Top repos', rows: top.map(r => r.name) },
    listB: { label: 'Top languages', rows: langs.map(l => l.name) },
    statA: ['Commits', fmt(t.commits)], statB: ['Active days', fmt(t.active_days)],
  },
  ...(ag && models.length ? [{
    ink: 'lavender', cw: 'cw1', cover: { name: models[0].name, tag: models[0].tool, cw: 'cw1', sub: '' },
    listA: { label: 'Top models', rows: models.map(m => m.name) },
    listB: { label: 'Top tools', rows: ag.tools.slice(0, 5).map(x => x.name) },
    statA: ['Prompts', fmt(t.prompts ?? 0)], statB: ['Agent hours', fmt(t.agent_hours ?? 0)],
  } satisfies PosterData] : []),
  ...(gh ? [{
    ink: 'lime', cw: 'cw2', cover: { name: status.title, tag: `${Y}`, cw: 'cw2', sub: '' },
    listA: { label: data.launches?.length ? 'Shipped' : 'Busiest repos', rows: (data.launches?.map(l => l.name) ?? top.map(r => r.name)).slice(0, 5) },
    listB: { label: 'On GitHub', rows: [`${fmt(gh.prs_merged)} PRs merged`, `${gh.repos_created} repos created`, `${fmt(gh.contributions)} contributions`] },
    statA: ['Longest streak', plural(data.heat.streak_days, 'day')], statB: ['Peak hour', `${c.peak_hour}:00`],
  } satisfies PosterData] : []),
];

const fc = data.first_commit;
const big = data.big_day;
const years = gh ? Object.keys(gh.yearly).filter(y => gh.yearly[y] > 0 || y === gh.since).sort() : [];
const recent = years.filter(y => y !== gh?.since && y !== String(Y)).slice(-3);

export const buildPages = (restart: () => void): Page[] => ([
  {
    id: 'loader', ink: 'lime', bar: 0,
    render: ({ next }) => <Loader year={`${Y}`} sub="in Code" hint="Tap or swipe up to begin" onStart={next} />,
  },
  {
    id: 'hello', ink: 'lavender', bar: 1.8,
    render: () => <Statement art={{ form: 'arcs', cw: 'cw1' }}
      headline={<>{data.name ? `Hey ${data.name}.` : 'Hey.'}<br />Your {Y} in code<br />is ready.</>}
      aside={agents.length
        ? `${plural(t.repos, 'repo')}, ${agents.length === 1 ? 'one agent' : `${agents.length} agents`} and a lot of nights.`
        : `${plural(t.repos, 'repo')} and ${plural(t.active_days, 'day')} at the keyboard.`} />,
  },
  t.tool_calls && {
    id: 'tool-calls', ink: 'lavender', bar: 5.9,
    render: () => <LiveCount cw="cw1"
      values={[0.58, 0.67, 0.76, 0.84, 0.91, 0.96, 1].map(k => Math.round(t.tool_calls! * k))}
      line1="tool calls ran on your behalf" line2="You asked. They did the typing." />,
  },
  fc && {
    id: 'first-commit', ink: 'coral', bar: 3.0, share: `My first real commit of ${Y} landed at ${fc.time} on ${fc.day}.`,
    render: () => <Dated art={{ form: 'glows', cw: 'cw3' }} kicker={`Your first real commit of ${Y}`}
      headline={fc.day} value={fc.time}
      chip={{ cover: { name: fc.repo, cw: 'cw3', sub: '' }, title: clip(fc.subject, 44), sub: fc.repo }}
      note={fc.hour < 5 ? <>A commit at <b>{fc.hour || 12} am</b>. It set the tone.</>
        : <>Then you kept going for <b>{t.active_days}</b> more days.</>} />,
  },
  t.prompts && {
    id: 'talked', ink: 'lime', bar: 1.8,
    render: () => <Statement art={{ form: 'diagonal', cw: 'cw2' }}
      headline={<>You did not type<br />much code this year.<br />You talked.</>} aside="Let's count." />,
  },
  t.prompts && {
    id: 'prompts', ink: 'lime', bar: tieredSeconds(t.prompts), share: `I sent ${fmt(t.prompts)} prompts to coding agents in ${Y}.`,
    render: () => <BigNumber art={{ form: 'diagonal', cw: 'cw2' }} value={t.prompts!} mode="tiered"
      words={['Chatty.', 'Persistent.', 'Relentless.', 'Okay, wow.']} inks={['lime', 'mint', 'teal', 'lavender']}
      label="prompts to your agents"
      para={<>{a2 ? <><b>{fmt(a1.prompts)}</b> to {a1.name} and <b>{fmt(a2.prompts)}</b> to {a2.name}. </> : <>All of them to {a1.name}. </>}
        {ag?.median_words ? <>Your median prompt ran <b>{ag.median_words}</b> words.</> : null}</>} />,
  },
  ag?.manners && {
    id: 'manners', ink: 'coral', bar: 1.8, share: `I said please ${fmt(ag.manners.please)} times this year and thanks ${ag.manners.thanks} times.`,
    render: () => <Statement art={{ form: 'glows', cw: 'cw3' }}
      headline={<>You said please<br /><b>{fmt(ag.manners!.please)}</b> times.<br />You said thanks <b>{fmt(ag.manners!.thanks)}</b>.</>}
      aside={<>You also hit stop mid-answer <b>{fmt(ag.manners!.interruptions)}</b> times.</>} />,
  },
  ag && ag.openers.length >= 3 && {
    id: 'openers', ink: 'coral', bar: 1.8, badge: ['TOP', `${Math.min(5, ag.openers.length)}`],
    render: () => <RankedRows art={{ form: 'corners', cw: 'cw3' }} title="Your opening words"
      items={ag.openers.slice(0, 5).map(([w, n]) => ({ name: w, value: `${fmt(n)} times`, hint: 'The first word of a prompt' }))} />,
  },
  a1 && {
    id: 'agents', ink: 'lime', bar: 2.6,
    render: () => <Split art={{ form: 'corners', cw: 'cw2' }}
      title={a2 ? (ag!.switch_month ? <>You switched sides<br />in {LONG[ag!.switch_month] ?? ag!.switch_month}</> : <>Two agents,<br />one year</>) : <>Your year<br />with {a1.name}</>}
      months={MONTHS} a={a2 ? a2.monthly : a1.monthly} b={a2 ? a1.monthly : a1.monthly.map(() => 0)}
      aName={a2 ? a2.name : a1.name} bName={a2 ? a1.name : ''}
      para={a2 && ag!.switch_month
        ? <>{a2.name} from <b>{a2.first}</b> to <b>{a2.last}</b>. Then {a1.name}, <b>{a1.streak} days</b> in a row at its longest.</>
        : <><b>{fmt(a1.prompts)}</b> prompts over <b>{fmt(a1.hours)}</b> hours. Longest run: <b>{a1.streak} days</b> without a day off.</>} />,
  },
  {
    id: 'clock-intro', ink: 'lavender', bar: 1.8,
    render: () => <Statement art={{ form: 'arcs', cw: 'cw1' }}
      headline={<>We also worked out<br />your coding hour.</>} aside="It explains a few things." />,
  },
  {
    id: 'clock', ink: 'lavender', bar: 3.0, share: `My peak coding hour in ${Y} was ${c.peak_hour}:00.`,
    render: () => <BigNumber art={{ form: 'arcs', cw: 'cw1' }} kicker="Your peak hour" text={`${String(c.peak_hour).padStart(2, '0')}:00`}
      label={t.prompts ? 'more commits and prompts than any other hour' : 'more commits than any other hour'}
      para={<><b>{fmt(c.night_commits)}</b> commits{c.night_prompts ? <> and <b>{fmt(c.night_prompts)}</b> prompts</> : null} landed
        between midnight and 5{' '}am. {c.top_weekday} was your busiest day.</>} />,
  },
  langs.length >= 2 && {
    id: 'langs-intro', ink: 'coral', bar: 1.8,
    render: () => <Statement art={{ form: 'rings', cw: 'cw3' }}
      headline={<>You wrote in<br /><b>{data.languages.count}</b> languages.</>} aside="One of them did most of the talking." />,
  },
  langs.length >= 2 && {
    id: 'langs', ink: 'coral', bar: 1.8, share: `My top languages of ${Y}: ${langs.map(l => l.name).join(', ')}.`, badge: ['TOP', `${langs.length}`],
    render: () => <RankedRows art={{ form: 'rings', cw: 'cw3', level: 0.5 }} title="Your top languages"
      items={langs.map(l => ({ name: l.name, value: `${short(l.lines)} lines`, hint: `${fmt(l.lines)} lines added across ${plural(l.repos, 'repo')}` }))} />,
  },
  {
    id: 'status', ink: 'lavender', bar: 3.0, share: `My ${Y} builder status: ${status.title}.`,
    render: () => <Hero kicker="Your builder status" title={status.title} ring={status.ring} glyph={status.glyph} para={status.para} />,
  },
  top.length >= 3 && {
    id: 'repos-intro', ink: 'coral', bar: 1.8,
    render: () => <Statement art={{ form: 'diagonal', cw: 'cw3' }}
      headline={<><b>{t.repos}</b> repos got<br />your attention.<br />{top.length === 5 ? 'Five' : 'A few'} got most of it.</>} aside="Counting down." />,
  },
  top.length >= 3 && countdown(2, <><b>{fmt(top[2].commits)}</b> commits across <b>{top[2].active_days}</b> active days.</>),
  top.length >= 3 && countdown(1, <><b>{fmt(top[1].commits)}</b> commits across <b>{top[1].active_days}</b> active days. The long game.</>),
  top.length >= 3 && countdown(0, <><b>{fmt(top[0].commits)}</b> commits in <b>{top[0].active_days}</b> active days. That is <b>{perDay(top[0])}</b> a day.</>),
  top.length >= 3 && {
    id: 'repos', ink: 'coral', bar: 1.8, share: `My top repos of ${Y}: ${top.map(r => r.name).join(', ')}.`, badge: ['TOP', `${top.length}`],
    render: () => <RankedCovers art={{ form: 'corners', cw: 'cw3' }} title="Your top repos" items={covers.slice(0, 5)} />,
  },
  data.launches && data.launches.length >= 2 && {
    id: 'launches-intro', ink: 'lavender', bar: 1.8,
    render: () => <Statement art={{ form: 'glows', cw: 'cw1' }}
      headline={<><b>{data.launches!.length}</b> things left<br />your laptop this year.</>} aside="Open the crate." />,
  },
  data.launches && data.launches.length >= 2 && {
    id: 'launches', ink: 'lavender', bar: 1.6, now: ['Shipped', `${data.launches.length} launches`],
    render: () => <Crate items={data.launches!.map((l, n) => ({
      name: l.name, tag: l.tag, cw: CWS[(n + 1) % 3], label: l.label, title: l.name, who: l.date, stat: l.fact,
    }))} />,
  },
  cards.length >= 3 && {
    id: 'cast-intro', ink: 'lavender', bar: 1.8,
    render: () => <Statement art={{ form: 'corners', cw: 'cw1' }}
      headline={<>Your top collaborators<br />were not human.</>} aside="Ranked by how much they wrote." />,
  },
  cards.length >= 3 && {
    id: 'cast', ink: 'lavender', bar: 1.2,
    render: () => <CardPack cards={cards} year={Y} title={['Your', `Top ${cards.length}`, 'Models']} heading="Your top model"
      caption={k => <>It wrote <b>{k.tokens}</b> tokens for you: <b>{k.share}</b> of everything your agents produced.</>} />,
  },
  big && {
    id: 'big-day-intro', ink: 'lime', bar: 1.8,
    render: () => <Statement art={{ form: 'portal', cw: 'cw2' }}
      headline={<>One day got<br />out of hand.</>} aside={`${big.day}. You know the one.`} />,
  },
  big && {
    id: 'big-day', ink: 'lime', bar: 3.0, share: `${fmt(big.commits)} commits in one day. ${big.day}, ${Y}.`,
    render: () => <BigNumber art={{ form: 'portal', cw: 'cw2', level: 0.7 }} kicker={big.day} value={big.commits}
      label="commits in one day"
      para={<><b>{fmt(big.top_repo_commits)}</b> went into {big.top_repo}{big.hour_commits ? <>, <b>{big.hour_commits}</b> of them in a single hour</> : null}.
        {big.session_tool_calls ? <> One agent session ran <b>{fmt(big.session_tool_calls)}</b> tool calls.</> : null}</>} />,
  },
  {
    id: 'year', ink: 'lime', bar: 2.6,
    render: () => <YearMap cw="cw2" weekly={data.heat.weekly} kicker="Your year as heat" title={`${LONG[data.heat.hot_month] ?? data.heat.hot_month} ran hot`}
      facts={[
        ['Active days', `${t.active_days} of ${t.window_days}`], ['Longest streak', plural(data.heat.streak_days, 'day')],
        ['Quietest stretch', plural(data.heat.gap_days, 'day')], ['Busiest week', plural(data.heat.busiest_week_commits, 'commit')],
      ]} />,
  },
  c.latest && {
    id: 'latest', ink: 'lavender', bar: 3.0, share: `My latest commit of ${Y} went in at ${c.latest.time}.`,
    render: () => <Dated art={{ form: 'glows', cw: 'cw1' }} kicker="Your latest night"
      headline={c.latest!.day} value={c.latest!.time}
      chip={{ cover: { name: c.latest!.repo, cw: 'cw1', sub: '' }, title: clip(c.latest!.subject, 44), sub: c.latest!.repo }}
      note="By then it was technically morning." />,
  },
  gh && years.length >= 2 && {
    id: 'time-machine', ink: 'lavender', bar: 1.8,
    render: () => <Statement art={{ form: 'starburst', cw: 'cw1', freezeAt: 2.4 }}
      tabs={[gh.since, ...recent, `${Y}`].slice(-5).map(y => ({ label: y, on: y === `${Y}` }))}
      headline={<>You joined GitHub<br />in {gh.since} and made<br /><b>{fmt(gh.yearly[gh.since] ?? 0)}</b> {gh.yearly[gh.since] === 1 ? 'contribution' : 'contributions'}.</>}
      aside={<>{recent.map(y => `${y}: ${fmt(gh.yearly[y])}. `).join('')}This year: <b>{fmt(gh.yearly[`${Y}`] ?? gh.contributions)}</b>.</>} />,
  },
  {
    id: 'outro', ink: 'coral', bar: 1.8,
    render: () => <Statement lockup art={{ form: 'arcs', cw: 'cw3' }} headline={`${Y}`}
      aside={data.quote ? <>"{data.quote.text}"{data.quote.note ? <><br />{data.quote.note}</> : null}</>
        : <>{plural(t.commits, 'commit')}. {plural(t.active_days, 'day')}. One year.</>} />,
  },
  {
    id: 'share', ink: 'coral', bar: 1.3,
    render: () => <ShareCards title={`Your ${Y} in code`} posters={posters} foot={`${Y} IN CODE`} />,
  },
  {
    id: 'cta', ink: 'lime', bar: 1.8,
    render: () => <Cta art={{ form: 'arcs', cw: 'cw2' }} title={<>See you<br />in {Y + 1}.</>}
      body="Ship something. Tell somebody this time." button="Play it again" onClick={restart} />,
  },
] as (Page | false | 0 | undefined | null)[]).filter((p): p is Page => Boolean(p));
