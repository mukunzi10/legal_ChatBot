import { Link, useNavigate } from 'react-router-dom';
import { isAuthenticated, getUserRole, logout, getUser } from '../services/auth';

export default function Navbar() {
  const navigate = useNavigate();
  const auth = isAuthenticated();
  const role = getUserRole();
  const user = getUser();

  return (
    <nav style={styles.nav} role="navigation" aria-label="Main navigation">
      <Link to="/" style={styles.brand}>⚖️ Rwanda Legal Chatbot</Link>
      <div style={styles.links}>
        <Link to="/chat" style={styles.link}>Chat</Link>
        {auth && <Link to="/saved" style={styles.link}>💾 Saved</Link>}
        {auth && role === 'admin' && <Link to="/admin" style={styles.link}>Admin</Link>}
        {auth ? (
          <>
            <span style={styles.user}>{user?.full_name}</span>
            <button onClick={logout} style={styles.btn}>Logout</button>
          </>
        ) : (
          <>
            <Link to="/login" style={styles.link}>Login</Link>
            <Link to="/register" style={styles.btnLink}>Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}

const styles = {
  nav: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 24px', background: '#1a237e', color: '#fff' },
  brand: { color: '#fff', textDecoration: 'none', fontWeight: 700, fontSize: 18 },
  links: { display: 'flex', alignItems: 'center', gap: 16 },
  link: { color: '#e8eaf6', textDecoration: 'none', fontSize: 14 },
  user: { color: '#c5cae9', fontSize: 13 },
  btn: { background: 'transparent', border: '1px solid #e8eaf6', color: '#e8eaf6', padding: '4px 12px', borderRadius: 4, cursor: 'pointer', fontSize: 13 },
  btnLink: { background: '#3949ab', color: '#fff', padding: '5px 14px', borderRadius: 4, textDecoration: 'none', fontSize: 13 }
};
