import { useState } from 'react';
import { forgotPassword, resetPassword } from '../services/api';
import { useNavigate } from 'react-router-dom';

export default function ForgotPassword() {
  const [step, setStep] = useState(1); // 1=email, 2=otp+new password
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleRequestOtp = async (e) => {
    e.preventDefault();
    try {
      await forgotPassword(email);
      setMsg('OTP sent to your email if it exists.');
      setStep(2);
    } catch { setError('Failed to send OTP'); }
  };

  const handleReset = async (e) => {
    e.preventDefault();
    try {
      await resetPassword({ email, otp, new_password: newPassword });
      navigate('/login', { state: { message: 'Password reset successful. Please sign in.' } });
    } catch (err) {
      setError(err.response?.data?.error || 'Reset failed');
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h2 style={styles.title}>Reset Password</h2>
        {msg && <p style={styles.success}>{msg}</p>}
        {error && <p style={styles.error} role="alert">{error}</p>}
        {step === 1 ? (
          <form onSubmit={handleRequestOtp}>
            <label style={styles.label}>Email Address</label>
            <input style={styles.input} type="email" required value={email} onChange={e => setEmail(e.target.value)} />
            <button style={styles.btn} type="submit">Send OTP</button>
          </form>
        ) : (
          <form onSubmit={handleReset}>
            <label style={styles.label}>OTP Code</label>
            <input style={styles.input} type="text" required value={otp} onChange={e => setOtp(e.target.value)} />
            <label style={styles.label}>New Password</label>
            <input style={styles.input} type="password" required minLength={8} value={newPassword} onChange={e => setNewPassword(e.target.value)} />
            <button style={styles.btn} type="submit">Reset Password</button>
          </form>
        )}
      </div>
    </div>
  );
}

const styles = {
  container: { display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '80vh', background: '#f5f5f5' },
  card: { background: '#fff', padding: 32, borderRadius: 8, boxShadow: '0 2px 12px rgba(0,0,0,0.1)', width: '100%', maxWidth: 400 },
  title: { marginBottom: 20, color: '#1a237e', textAlign: 'center' },
  label: { display: 'block', marginBottom: 4, fontSize: 13, color: '#555' },
  input: { width: '100%', padding: '10px 12px', marginBottom: 16, border: '1px solid #ddd', borderRadius: 4, fontSize: 14, boxSizing: 'border-box' },
  btn: { width: '100%', padding: '11px', background: '#1a237e', color: '#fff', border: 'none', borderRadius: 4, fontSize: 15, cursor: 'pointer' },
  error: { color: '#c62828', background: '#ffebee', padding: '8px 12px', borderRadius: 4, marginBottom: 12, fontSize: 13 },
  success: { color: '#2e7d32', background: '#e8f5e9', padding: '8px 12px', borderRadius: 4, marginBottom: 12, fontSize: 13 }
};
