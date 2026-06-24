import { useEffect, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { getDashboard, getScenarios, DashboardSummary, Scenario } from '../api/compensation';
import MetricCard from '../components/MetricCard';

type Page = 'statement' | 'scenarios' | 'team';

const fmtEur = (v: number) => '€' + v.toLocaleString('en-US', { maximumFractionDigits: 0 });

export default function Dashboard() {
  const { user, logout, token } = useAuth();
  const [data, setData]         = useState<DashboardSummary | null>(null);
  const [page, setPage]         = useState<Page>('statement');
  const [error, setError]       = useState('');

  useEffect(() => {
    if (!token) return;
    getDashboard().then(setData).catch(() => setError('Failed to load data.'));
  }, [token]);

  if (error) return <div style={s.err}>{error}</div>;
  if (!data || !data.profile) return <div style={s.loading}>Loading…</div>;

  const emp = data.profile;
  const base = data.scenarios.find(sc => sc.scenario === 'base');

  const navItems: [Page, string][] = [
    ['statement', 'My Statement'],
    ['scenarios', 'Scenarios'],
  ];
  if (user?.role === 'manager' || user?.role === 'hr' || user?.role === 'admin') {
    navItems.push(['team', 'My Team']);
  }

  return (
    <div style={s.shell}>
      <aside style={s.sidebar}>
        <div>
          <p style={s.sideTitle}>📊 Comp Suite</p>
          <p style={s.sideName}>{emp.name}</p>
          <p style={s.sideMeta}>Level {emp.level} · {emp.department}</p>
          <p style={s.sideMeta}>{user?.role}</p>
        </div>
        <nav style={s.nav}>
          {navItems.map(([id, label]) => (
            <button key={id} style={{ ...s.navBtn, ...(page === id ? s.navActive : {}) }} onClick={() => setPage(id)}>
              {label}
            </button>
          ))}
        </nav>
        <button style={s.logoutBtn} onClick={logout}>Logout</button>
      </aside>

      <main style={s.main}>
        {page === 'statement' && base && (
          <>
            <h2 style={s.heading}>My Compensation — {emp.name}</h2>
            <p style={s.sub}>{emp.department} · Level {emp.level} · {emp.region} · Hire year {emp.hire_year}</p>
            <div style={s.grid}>
              <MetricCard label="Total Comp"  value={fmtEur(base.total_comp)} />
              <MetricCard label="Base Salary" value={fmtEur(base.base_salary)} />
              <MetricCard label="Bonus"       value={fmtEur(base.bonus)} />
              <MetricCard label="Equity"      value={fmtEur(base.equity)} />
            </div>
          </>
        )}

        {page === 'scenarios' && (
          <>
            <h2 style={s.heading}>Compensation Scenarios</h2>
            <p style={s.sub}>Base (current) · Target (+5% salary, +15% bonus) · Stretch (+12% salary, +40% bonus, +60% equity)</p>
            <div style={s.grid}>
              {data.scenarios.map(sc => (
                <div key={sc.scenario} style={s.scenarioCard}>
                  <h3 style={s.scenarioTitle}>{sc.scenario.charAt(0).toUpperCase() + sc.scenario.slice(1)}</h3>
                  <p style={s.scenarioTotal}>{fmtEur(sc.total_comp)}</p>
                  <table style={s.scenarioTable}>
                    <tbody>
                      <tr><td style={s.tdL}>Base Salary</td><td style={s.tdR}>{fmtEur(sc.base_salary)}</td></tr>
                      <tr><td style={s.tdL}>Bonus</td>      <td style={s.tdR}>{fmtEur(sc.bonus)}</td></tr>
                      <tr><td style={s.tdL}>Equity</td>     <td style={s.tdR}>{fmtEur(sc.equity)}</td></tr>
                    </tbody>
                  </table>
                  {base && sc.scenario !== 'base' && (
                    <p style={{ ...s.uplift, color: '#16a34a' }}>
                      +{fmtEur(sc.total_comp - base.total_comp)} ({((sc.total_comp - base.total_comp) / base.total_comp * 100).toFixed(1)}%) vs Base
                    </p>
                  )}
                </div>
              ))}
            </div>
          </>
        )}

        {page === 'team' && (
          <>
            <h2 style={s.heading}>My Team</h2>
            {data.reports.length === 0
              ? <p style={s.sub}>No direct reports found.</p>
              : (
                <table style={s.table}>
                  <thead><tr>{['Name','Dept','Level','Region'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
                  <tbody>
                    {data.reports.map(r => (
                      <tr key={r.employee_id}>
                        <td style={s.td}>{r.name}</td>
                        <td style={s.td}>{r.department}</td>
                        <td style={s.td}>{r.level}</td>
                        <td style={s.td}>{r.region}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )
            }
          </>
        )}
      </main>
    </div>
  );
}

const s: Record<string, React.CSSProperties> = {
  shell:        { display: 'flex', minHeight: '100vh', fontFamily: 'system-ui,sans-serif' },
  sidebar:      { width: 220, background: '#0d1117', color: '#c9d1d9', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', padding: '1.5rem 1rem' },
  sideTitle:    { fontSize: '1rem', fontWeight: 700, color: '#58a6ff', marginBottom: 4 },
  sideName:     { fontWeight: 600, fontSize: '0.9rem', margin: '0 0 2px' },
  sideMeta:     { fontSize: '0.72rem', color: '#8b949e', margin: '0 0 2px' },
  nav:          { display: 'flex', flexDirection: 'column', gap: 4, marginTop: '1.5rem' },
  navBtn:       { background: 'none', border: 'none', color: '#8b949e', textAlign: 'left', padding: '0.5rem 0.7rem', borderRadius: 6, cursor: 'pointer', fontSize: '0.85rem' },
  navActive:    { background: '#21262d', color: '#c9d1d9', fontWeight: 600 },
  logoutBtn:    { background: 'none', border: '1px solid #30363d', color: '#8b949e', borderRadius: 6, padding: '0.5rem', cursor: 'pointer', fontSize: '0.82rem' },
  main:         { flex: 1, padding: '2rem', background: '#f6f8fa', overflowY: 'auto' as const },
  heading:      { fontSize: '1.3rem', fontWeight: 700, color: '#1a237e', margin: '0 0 0.3rem' },
  sub:          { color: '#546e7a', fontSize: '0.85rem', margin: '0 0 1.2rem' },
  grid:         { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: '1rem' },
  loading:      { padding: '2rem', textAlign: 'center' as const, color: '#546e7a' },
  err:          { padding: '2rem', textAlign: 'center' as const, color: '#c62828' },
  scenarioCard: { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 8, padding: '1.2rem' },
  scenarioTitle:{ fontSize: '1rem', fontWeight: 700, color: '#1a237e', margin: '0 0 0.3rem' },
  scenarioTotal:{ fontSize: '1.6rem', fontWeight: 700, color: '#111', margin: '0 0 0.8rem' },
  scenarioTable:{ width: '100%', borderCollapse: 'collapse' as const, fontSize: '0.85rem' },
  tdL:          { padding: '3px 0', color: '#546e7a' },
  tdR:          { padding: '3px 0', textAlign: 'right' as const, fontWeight: 600 },
  uplift:       { marginTop: '0.8rem', fontSize: '0.82rem', fontWeight: 600 },
  table:        { width: '100%', borderCollapse: 'collapse' as const, fontSize: '0.85rem' },
  th:           { background: '#e8eaf6', padding: '0.5rem 0.7rem', textAlign: 'left' as const, fontWeight: 600, color: '#1a237e' },
  td:           { padding: '0.45rem 0.7rem', borderBottom: '1px solid #e0e0e0' },
};
