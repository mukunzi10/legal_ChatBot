import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { login } from '../services/api';
import { saveToken, saveUser } from '../services/auth';

export default function Login() {
  const [form, setForm] = useState({ email: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(''); setLoading(true);
    try {
      const res = await login(form);
      saveToken(res.data.access_token);
      saveUser(res.data.user);
      navigate(res.data.user.role === 'admin' ? '/admin' : '/select-role');
    } catch (err) {
      setError(err.response?.data?.error || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div style={s.page}>
      <div style={s.card}>
        <div style={s.brand}>⚖️</div>
        <h2 style={s.title}>Sign In</h2>
        {error && <p style={s.error} role="alert">{error}</p>}
        <form onSubmit={handleSubmit}>
          <label style={s.label}>Email</label>
          <input style={s.input} type="email" required autoComplete="email"
            value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
          <label style={s.label}>Password</label>
          <input style={s.input} type="password" required autoComplete="current-password"
            value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
          <button style={s.btn} type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
        <p style={s.footer}>
          <Link to="/forgot-password" style={s.link}>Forgot password?</Link>
          {' · '}
          <Link to="/register" style={s.link}>Create account</Link>
        </p>
      </div>
    </div>
  );
}

const s = {
  page:  { display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', background: '#1a1a2e', padding: 16 },
  card:  { background: '#212121', padding: '32px 28px', borderRadius: 12, boxShadow: '0 4px 24px rgba(0,0,0,0.4)', width: '100%', maxWidth: 400 },
  brand: { textAlign: 'center', fontSize: 40, marginBottom: 8 },
  title: { marginBottom: 24, color: '#e8eaf6', textAlign: 'center', fontSize: 22, fontWeight: 700 },
  label: { display: 'block', marginBottom: 6, fontSize: 13, color: '#9fa8da' },
  input: { width: '100%', padding: '11px 14px', marginBottom: 16, background: '#2f2f2f', border: '1px solid #3a3a5e', borderRadius: 8, fontSize: 14, color: '#ececec', boxSizing: 'border-box', outline: 'none' },
  btn:   { width: '100%', padding: 12, background: '#3949ab', color: '#fff', border: 'none', borderRadius: 8, fontSize: 15, cursor: 'pointer', fontWeight: 600, marginTop: 4 },
  error: { color: '#ef9a9a', background: 'rgba(198,40,40,0.15)', padding: '8px 12px', borderRadius: 6, marginBottom: 14, fontSize: 13 },
  footer:{ textAlign: 'center', marginTop: 20, fontSize: 13, color: '#7986cb' },
  link:  { color: '#9fa8da', textDecoration: 'none' },
};
