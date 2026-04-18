import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { register } from '../services/api';

export default function Register() {
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(''); setLoading(true);
    try {
      await register(form);
      navigate('/login', { state: { message: 'Registration successful. Please sign in.' } });
    } catch (err) {
      setError(err.response?.data?.error || 'Registration failed');
    } finally { setLoading(false); }
  };

  return (
    <div style={s.page}>
      <div style={s.card}>
        <div style={s.brand}>⚖️</div>
        <h2 style={s.title}>Create Account</h2>
        {error && <p style={s.error} role="alert">{error}</p>}
        <form onSubmit={handleSubmit}>
          <label style={s.label}>Full Name</label>
          <input style={s.input} type="text" required autoComplete="name"
            value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} />
          <label style={s.label}>Email</label>
          <input style={s.input} type="email" required autoComplete="email"
            value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
          <label style={s.label}>Password</label>
          <input style={s.input} type="password" required minLength={8} autoComplete="new-password"
            value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
          <button style={s.btn} type="submit" disabled={loading}>
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>
        <p style={s.footer}>
          Already have an account? <Link to="/login" style={s.link}>Sign in</Link>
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
