import { useTheme } from '../context/ThemeContext';
import { useNavigate } from 'react-router-dom';

const COLOR_MODES = [
  { key: 'light', label: 'Light', icon: '☀️' },
  { key: 'auto',  label: 'Auto',  icon: '⚙️' },
  { key: 'dark',  label: 'Dark',  icon: '🌙' },
];

export default function Appearance() {
  const { mode, setColorMode, theme } = useTheme();
  const navigate = useNavigate();

  const handleSelect = (key) => {
    setColorMode(key);
    // Stay on page — user sees the change instantly
  };

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '32px 20px', background: theme.bg, color: theme.text }}>
      <div style={{ maxWidth: 520, margin: '0 auto' }}>

        {/* Back button */}
        <button
          onClick={() => navigate(-1)}
          style={{ background: 'none', border: 'none', cursor: 'pointer', color: theme.textMuted, fontSize: 14, marginBottom: 20, padding: 0, display: 'flex', alignItems: 'center', gap: 6 }}
        >
          ← Back
        </button>

        <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, marginTop: 0, color: theme.text }}>
          Appearance
        </h2>
        <p style={{ color: theme.textMuted, fontSize: 14, marginBottom: 32, marginTop: 0 }}>
          Choose how the app looks. Changes apply instantly.
        </p>

        {/* Color mode selector */}
        <section style={{ marginBottom: 40 }}>
          <h3 style={{ fontSize: 13, fontWeight: 600, color: theme.textMuted, marginBottom: 14, marginTop: 0, textTransform: 'uppercase', letterSpacing: 0.8 }}>
            Color Mode
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            {COLOR_MODES.map(cm => {
              const selected = mode === cm.key;
              return (
                <button
                  key={cm.key}
                  onClick={() => handleSelect(cm.key)}
                  aria-pressed={selected}
                  aria-label={`${cm.label} mode`}
                  style={{
                    borderRadius: 12,
                    padding: '16px 10px',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    gap: 10,
                    border: `2px solid ${selected ? '#3b82f6' : theme.border}`,
                    background: selected
                      ? (theme.bg === '#f5f5f0' ? '#e8f0fe' : '#1e2a4a')
                      : theme.bgCard,
                    boxShadow: selected ? '0 0 0 3px rgba(59,130,246,0.25)' : 'none',
                    transition: 'all 0.15s ease',
                    outline: 'none',
                  }}
                >
                  {/* Preview thumbnail */}
                  <div style={{ width: '100%', borderRadius: 8, overflow: 'hidden', border: `1px solid ${theme.border}` }}>
                    {cm.key === 'light' && (
                      <div style={{ background: '#f5f5f0', padding: 8, height: 72 }}>
                        <div style={{ background: '#e8e8e0', borderRadius: 8, padding: '3px 6px', width: '55%', marginLeft: 'auto', marginBottom: 5, fontSize: 8, color: '#555' }}>▬▬▬</div>
                        <div style={{ fontSize: 8, color: '#888', marginBottom: 3 }}>▬▬▬▬▬</div>
                        <div style={{ fontSize: 8, color: '#888', marginBottom: 8 }}>▬▬▬▬▬▬</div>
                        <div style={{ background: '#fff', borderRadius: 5, height: 16, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 5 }}>
                          <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#c2410c' }} />
                        </div>
                      </div>
                    )}
                    {cm.key === 'dark' && (
                      <div style={{ background: '#212121', padding: 8, height: 72 }}>
                        <div style={{ background: '#1a1a2e', borderRadius: 8, padding: '3px 6px', width: '55%', marginLeft: 'auto', marginBottom: 5, fontSize: 8, color: '#9fa8da' }}>▬▬▬</div>
                        <div style={{ fontSize: 8, color: '#7986cb', marginBottom: 3 }}>▬▬▬▬▬</div>
                        <div style={{ fontSize: 8, color: '#7986cb', marginBottom: 8 }}>▬▬▬▬▬▬</div>
                        <div style={{ background: '#2f2f2f', borderRadius: 5, height: 16, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 5 }}>
                          <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#c2410c' }} />
                        </div>
                      </div>
                    )}
                    {cm.key === 'auto' && (
                      <div style={{ display: 'flex', height: 72 }}>
                        <div style={{ flex: 1, background: '#f5f5f0', padding: 8 }}>
                          <div style={{ fontSize: 7, color: '#888', marginBottom: 3 }}>▬▬▬</div>
                          <div style={{ fontSize: 7, color: '#888' }}>▬▬▬▬</div>
                        </div>
                        <div style={{ flex: 1, background: '#212121', padding: 8 }}>
                          <div style={{ fontSize: 7, color: '#9fa8da', marginBottom: 3 }}>▬▬▬</div>
                          <div style={{ fontSize: 7, color: '#7986cb' }}>▬▬▬▬</div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Label row */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <span style={{ fontSize: 15 }}>{cm.icon}</span>
                    <span style={{ fontSize: 13, fontWeight: 600, color: theme.text }}>{cm.label}</span>
                    {selected && (
                      <span style={{ fontSize: 11, background: '#3b82f6', color: '#fff', borderRadius: 10, padding: '1px 7px', fontWeight: 600 }}>
                        Active
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Current mode info */}
        <div style={{
          background: theme.bgCard,
          border: `1px solid ${theme.border}`,
          borderRadius: 10,
          padding: '14px 16px',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
        }}>
          <span style={{ fontSize: 20 }}>
            {mode === 'light' ? '☀️' : mode === 'dark' ? '🌙' : '⚙️'}
          </span>
          <div>
            <div style={{ color: theme.text, fontSize: 14, fontWeight: 600 }}>
              {mode === 'light' ? 'Light mode active' : mode === 'dark' ? 'Dark mode active' : 'Following system preference'}
            </div>
            <div style={{ color: theme.textMuted, fontSize: 12, marginTop: 2 }}>
              {mode === 'auto'
                ? 'Automatically switches based on your device settings'
                : `The app will always use ${mode} mode`}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
