import { useTheme } from '../context/ThemeContext';
import { useNavigate } from 'react-router-dom';

const COLOR_MODES = [
  {
    key: 'light',
    label: 'Light',
    preview: (
      <div style={{ background: '#f5f5f0', borderRadius: 8, padding: 10, height: 80, position: 'relative' }}>
        <div style={{ background: '#e8e8e0', borderRadius: 10, padding: '4px 8px', width: '60%', marginLeft: 'auto', marginBottom: 6, fontSize: 9, color: '#555' }}>▬▬▬▬</div>
        <div style={{ fontSize: 9, color: '#888', marginBottom: 3 }}>▬▬▬▬▬</div>
        <div style={{ fontSize: 9, color: '#888' }}>▬▬▬▬▬▬▬</div>
        <div style={{ position: 'absolute', bottom: 8, left: 8, right: 8, background: '#fff', borderRadius: 6, height: 18, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#c2410c' }} />
        </div>
      </div>
    )
  },
  {
    key: 'auto',
    label: 'Auto',
    preview: (
      <div style={{ borderRadius: 8, overflow: 'hidden', height: 80, position: 'relative', display: 'flex' }}>
        <div style={{ flex: 1, background: '#f5f5f0', padding: 10 }}>
          <div style={{ fontSize: 9, color: '#888', marginBottom: 3 }}>▬▬▬</div>
          <div style={{ fontSize: 9, color: '#888' }}>▬▬▬▬▬</div>
        </div>
        <div style={{ flex: 1, background: '#2f2f2f', padding: 10 }}>
          <div style={{ background: '#1a1a2e', borderRadius: 6, padding: '2px 6px', width: '80%', marginLeft: 'auto', marginBottom: 4, fontSize: 9, color: '#9fa8da' }}>▬▬▬</div>
          <div style={{ fontSize: 9, color: '#7986cb', marginBottom: 2 }}>▬▬▬▬</div>
        </div>
        <div style={{ position: 'absolute', bottom: 8, left: 8, right: 8, background: 'rgba(255,255,255,0.9)', borderRadius: 6, height: 18, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#c2410c' }} />
        </div>
      </div>
    )
  },
  {
    key: 'dark',
    label: 'Dark',
    preview: (
      <div style={{ background: '#212121', borderRadius: 8, padding: 10, height: 80, position: 'relative' }}>
        <div style={{ background: '#1a1a2e', borderRadius: 10, padding: '4px 8px', width: '60%', marginLeft: 'auto', marginBottom: 6, fontSize: 9, color: '#9fa8da' }}>▬▬▬▬</div>
        <div style={{ fontSize: 9, color: '#7986cb', marginBottom: 3 }}>▬▬▬▬▬</div>
        <div style={{ fontSize: 9, color: '#7986cb' }}>▬▬▬▬▬▬▬</div>
        <div style={{ position: 'absolute', bottom: 8, left: 8, right: 8, background: '#2f2f2f', borderRadius: 6, height: 18, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#c2410c' }} />
        </div>
      </div>
    )
  },
];

export default function Appearance() {
  const { mode, setColorMode, theme } = useTheme();
  const navigate = useNavigate();

  return (
    <div style={{ ...s.page, background: theme.bg, color: theme.text }}>
      <div style={s.container}>
        <h2 style={{ ...s.heading, color: theme.text }}>Appearance</h2>

        {/* Color mode */}
        <section style={s.section}>
          <h3 style={{ ...s.sectionTitle, color: theme.textMuted }}>Color mode</h3>
          <div style={s.grid}>
            {COLOR_MODES.map(cm => (
              <button
                key={cm.key}
                style={{
                  ...s.modeCard,
                  background: theme.bgCard,
                  border: `2px solid ${mode === cm.key ? '#3b82f6' : theme.border}`,
                  boxShadow: mode === cm.key ? '0 0 0 1px #3b82f6' : 'none',
                }}
                onClick={() => { setColorMode(cm.key); navigate(-1); }}
                aria-pressed={mode === cm.key}
                aria-label={`${cm.label} mode`}
              >
                <div style={s.previewWrap}>{cm.preview}</div>
                <span style={{ ...s.modeLabel, color: theme.text }}>{cm.label}</span>
              </button>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

const s = {
  page:         { flex: 1, overflowY: 'auto', padding: '32px 20px' },
  container:    { maxWidth: 600, margin: '0 auto' },
  heading:      { fontSize: 22, fontWeight: 700, marginBottom: 28, marginTop: 0 },
  section:      { marginBottom: 36 },
  sectionTitle: { fontSize: 14, fontWeight: 600, marginBottom: 16, marginTop: 0 },
  grid:         { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14 },
  modeCard:     { borderRadius: 12, padding: 10, cursor: 'pointer', display: 'flex', flexDirection: 'column', gap: 10, transition: 'border-color 0.15s' },
  previewWrap:  { borderRadius: 8, overflow: 'hidden' },
  modeLabel:    { fontSize: 13, textAlign: 'center', fontWeight: 500 },
};
