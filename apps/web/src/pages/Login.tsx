import { useState, FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function Login() {
  const { login } = useAuth();
  const navigate  = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error,    setError]    = useState('');
  const [loading,  setLoading]  = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(username.trim(), password);
      navigate('/', { replace: true });
    } catch {
      setError('Invalid credentials. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={s.page}>
      <div style={s.card}>
        <h1 style={s.title}>📊 Comp Statement Suite</h1>
        <p style={s.sub}>HR Compensation Portal — Demo</p>
        <form onSubmit={handleSubmit} style={s.form}>
          <label style={s.label}>Username</label>
          <input style={s.input} value={username} onChange={e => setUsername(e.target.value)} autoComplete="username" required placeholder="admin" />
          <label style={s.label}>Password</label>
          <input style={s.input} type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" required />
          {error && <p style={s.err}>{error}</p>}
          <button style={{ ...s.btn, opacity: loading ? 0.6 : 1 }} disabled={loading}>
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>
        <p style={s.hint}>Demo password: <code>CompSuite2025!</code> — see DEMO_CREDENTIALS.md</p>
      </div>
    </div>
  );
}

const s: Record<string, React.CSSProperties> = {
  page: { minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f0f4ff' },
  card: { background: '#fff', borderRadius: 12, padding: '2.5rem 2rem', width: 360, boxShadow: '0 4px 24px rgba(0,0,0,0.08)' },
  title:{ margin: '0 0 4px', fontSize: '1.4rem', fontWeight: 700, color: '#1a237e' },
  sub:  { color: '#546e7a', fontSize: '0.85rem', margin: '0 0 1.5rem' },
  form: { display: 'flex', flexDirection: 'column', gap: '0.5rem' },
  label:{ fontSize: '0.82rem', fontWeight: 600, color: '#37474f' },
  input:{ padding: '0.6rem 0.8rem', borderRadius: 6, border: '1px solid #cfd8dc', fontSize: '0.9rem' },
  err:  { color: '#c62828', fontSize: '0.82rem', margin: 0 },
  btn:  { marginTop: '0.4rem', padding: '0.7rem', background: '#1f6feb', color: '#fff', border: 'none', borderRadius: 6, fontWeight: 600, cursor: 'pointer' },
  hint: { marginTop: '1rem', fontSize: '0.75rem', color: '#90a4ae', textAlign: 'center' },
};
