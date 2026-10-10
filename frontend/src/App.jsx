import { useEffect, useState } from 'react';
const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
export default function App() {
  const [api, setApi] = useState('Checking API…');
  const [db, setDb] = useState('—');
  useEffect(() => {
    let active = true;
    fetch(`${API}/health/`).then(async r => { const d = await r.json(); if (!r.ok) throw Error(); return d; })
      .then(d => { if (active) { setApi('Connected'); setDb(d.database); } })
      .catch(() => { if (active) { setApi('Not connected'); setDb('unavailable'); } });
    return () => { active = false; };
  }, []);
  return <main className="page">
    <nav className="nav"><div className="mark">DI</div><b>DevInterview</b><span className="tag">INDEPENDENT PROJECT</span></nav>
    <section className="hero"><p className="eyebrow">YOUR INTERVIEW PREPARATION SPACE</p>
      <h1>Build skills.<br/><span>Land the role.</span></h1>
      <p className="intro">A focused place to practise programming, data structures, databases, system design, and real-world technical interviews.</p>
      <div className="status-row"><div className="status-card"><small>Backend API</small><strong>{api}</strong></div><div className="status-card"><small>MongoDB</small><strong>{db}</strong></div></div>
    </section>
    <section className="next"><p className="eyebrow">FOUNDATION SET UP</p><h2>Next: authentication and syllabus</h2><p>We’ll build independent registration and login, then load the agreed interview syllabus into MongoDB.</p></section>
    <footer>Developer Interview Platform · v0.1.0</footer>
  </main>;
}
