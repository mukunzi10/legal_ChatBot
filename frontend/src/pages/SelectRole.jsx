import { useNavigate } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';

const ROLES = [
  { key: 'citizen',             icon: '👤', title: 'Citizen',             desc: 'Plain language explanations of your legal rights and protections.' },
  { key: 'law_student',         icon: '🎓', title: 'Law Student',         desc: 'Simplified answers plus formal legal provisions and article references.' },
  { key: 'professional_lawyer', icon: '⚖️', title: 'Professional Lawyer', desc: 'Full statutory text, offense classification, penalties, and severity ratings.' },
];

export default function SelectRole() {
  const navigate = useNavigate();
  const { theme } = useTheme();
  const handleSelect = (key) => { sessionStorage.setItem('session_role', key); navigate('/chat'); };

  return (
    <div style={{ minHeight: '100vh', background: theme.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px 16px' }}>
      <div style={{ maxWidth: 860, width: '100%', textAlign: 'center' }}>
        <div style={{ fontSize: 48, marginBottom: 8 }}>⚖️</div>
        <h2 style={{ color: theme.text, fontSize: 'clamp(20px, 4vw, 26px)', marginBottom: 8, fontWeight: 700 }}>
          How are you using the Legal Assistant?
        </h2>
        <p style={{ color: theme.textMuted, fontSize: 'clamp(13px, 2vw, 15px)', marginBottom: 36 }}>
          Select your role so we can tailor responses to your level of expertise.
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
          {ROLES.map(role => (
            <button
              key={role.key}
              style={{
                background: theme.bgCard,
                border: `2px solid ${theme.border}`,
                borderRadius: 12,
                padding: '28px 20px',
                cursor: 'pointer',
                textAlign: 'center',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: 10,
                transition: 'border-color 0.2s, transform 0.15s',
              }}
              onMouseEnter={e => { e.currentTarget.style.borderColor = theme.accent; e.currentTarget.style.transform = 'translateY(-2px)'; }}
              onMouseLeave={e => { e.currentTarget.style.borderColor = theme.border; e.currentTarget.style.transform = 'none'; }}
              onClick={() => handleSelect(role.key)}
              aria-label={`Select ${role.title}`}
            >
              <span style={{ fontSize: 44 }}>{role.icon}</span>
              <h3 style={{ color: theme.text, fontSize: 17, margin: 0, fontWeight: 600 }}>{role.title}</h3>
              <p style={{ color: theme.textMuted, fontSize: 13, margin: 0, lineHeight: 1.5 }}>{role.desc}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
