import { useNavigate } from 'react-router-dom';

const ROLES = [
  { key: 'citizen',             icon: '👤', title: 'Citizen',             desc: 'Plain language explanations of your legal rights and protections.' },
  { key: 'law_student',         icon: '🎓', title: 'Law Student',         desc: 'Simplified answers plus formal legal provisions and article references.' },
  { key: 'professional_lawyer', icon: '⚖️', title: 'Professional Lawyer', desc: 'Full statutory text, offense classification, penalties, and severity ratings.' },
];

export default function SelectRole() {
  const navigate = useNavigate();
  const handleSelect = (key) => { sessionStorage.setItem('session_role', key); navigate('/chat'); };

  return (
    <div style={s.page}>
      <div style={s.container}>
        <div style={s.brand}>⚖️</div>
        <h2 style={s.title}>How are you using the Legal Assistant?</h2>
        <p style={s.subtitle}>Select your role so we can tailor responses to your level of expertise.</p>
        <div style={s.grid}>
          {ROLES.map(role => (
            <button key={role.key} style={s.card} onClick={() => handleSelect(role.key)} aria-label={`Select ${role.title}`}>
              <span style={s.icon}>{role.icon}</span>
              <h3 style={s.roleTitle}>{role.title}</h3>
              <p style={s.roleDesc}>{role.desc}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

const s = {
  page:      { minHeight: '100vh', background: '#1a1a2e', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px 16px' },
  container: { maxWidth: 860, width: '100%', textAlign: 'center' },
  brand:     { fontSize: 48, marginBottom: 8 },
  title:     { color: '#e8eaf6', fontSize: 'clamp(20px, 4vw, 26px)', marginBottom: 8, fontWeight: 700 },
  subtitle:  { color: '#7986cb', fontSize: 'clamp(13px, 2vw, 15px)', marginBottom: 36 },
  grid:      { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 },
  card: {
    background: '#212121', border: '2px solid #2f2f4f', borderRadius: 12,
    padding: '28px 20px', cursor: 'pointer', textAlign: 'center',
    display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10,
    transition: 'border-color 0.2s, transform 0.15s',
  },
  icon:      { fontSize: 44 },
  roleTitle: { color: '#e8eaf6', fontSize: 17, margin: 0, fontWeight: 600 },
  roleDesc:  { color: '#7986cb', fontSize: 13, margin: 0, lineHeight: 1.5 },
};
