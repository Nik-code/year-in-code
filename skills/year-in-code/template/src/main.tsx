import { StrictMode, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Shell } from './Shell';
import { buildPages } from './stories';
import { data } from './data';
import './styles.css';

function App() {
  const [run, setRun] = useState(0);
  const pages = useMemo(() => buildPages(() => { history.replaceState(null, '', '#loader'); setRun(n => n + 1); }), []);
  return <Shell key={run} pages={pages} />;
}

document.title = `${data.name ? `${data.name}'s ` : ''}${data.year} in code`;

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
