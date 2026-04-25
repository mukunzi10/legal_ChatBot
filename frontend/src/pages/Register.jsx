import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { register } from '../services/api';
import { useTheme } from '../context/ThemeContext';

export default function Register() {
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { theme } = useTheme();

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

  const inputStyle = { width: '100%', padding: '11px 14px', marginBottom: 16, background: theme.bgInput, border: `1px solid ${theme.inputBorder}`, borderRadius: 8, fontSize: 14, color: theme.text, boxSizing: 'border-box', outline: 'none' };
  const labelStyle = { display: 'block', marginBottom: 6, fontSize: 13, color: theme.textMuted };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', background: theme.bg, padding: 16 }}>
      <div style={{ background: theme.bgCard, padding: '32px 28px', borderRadius: 12, boxShadow: `0 4px 24px ${theme.shadow}`, width: '100%', maxWidth: 400, border: `1px solid ${theme.border}` }}>
        <div style={{ textAlign: 'center', fontSize: 40, marginBottom: 8 }}>⚖️</div>
        <h2 style={{ marginBottom: 24, color: theme.text, textAlign: 'center', fontSize: 22, fontWeight: 700 }}>Create Account</h2>
        {error && <p style={{ color: '#ef9a9a', background: 'rgba(198,40,40,0.15)', padding: '8px 12px', borderRadius: 6, marginBottom: 14, fontSize: 13 }} role="alert">{error}</p>}
        <form onSubmit={handleSubmit}>
          <label style={labelStyle}>Full Name</label>
          <input style={inputStyle} type="text" required autoComplete="name"
            value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} />
          <label style={labelStyle}>Email</label>
          <input style={inputStyle} type="email" required autoComplete="email"
            value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
          <label style={labelStyle}>Password</label>
          <input style={inputStyle} type="password" required minLength={8} autoComplete="new-password"
            value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
          <button
            style={{ width: '100%', padding: 12, background: theme.accent, color: theme.accentText, border: 'none', borderRadius: 8, fontSize: 15, cursor: 'pointer', fontWeight: 600, marginTop: 4 }}
            type="submit" disabled={loading}>
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>
        <p style={{ textAlign: 'center', marginTop: 20, fontSize: 13, color: theme.textFaint }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: theme.textMuted, textDecoration: 'none' }}>Sign in</Link>
        </p>
      </div>
    </div>
  );
}
