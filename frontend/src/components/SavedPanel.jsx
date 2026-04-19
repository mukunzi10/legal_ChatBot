import { useState, useEffect } from 'react';
import { getSavedSessions, unsaveSession } from '../services/api';

const ROLE_ICONS = { citizen: '👤', law_student: '🎓', professional_lawyer: '⚖️' };

export default function SavedPanel({ searchQuery = '', navigate, showAll = false }) {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    getSavedSessions()
      .then(r => setSessions(r.data))
      .catch(() => setError('Failed to load saved chats.'))
      .finally(() => setLoading(false));
  }, []);

  const filtered = sessions.filter(s =>
    !searchQuery || (s.title || '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleOpen = (s) => {
    sessionStorage.setItem('session_role', s.session_role || 'citizen');
    sessionStorage.setItem('resume_session_id', s.session_id);
    navigate('/chat');
  };

  const handleRemove = async (e, id) => {
    e.stopPropagation();
    try {
      await unsaveSession(id);
      setSessions(prev => prev.filter(s => s.session_id !== id));
    } catch {
      alert('Failed to remove session. Please try again.');
    }
  };

  if (loading) return <p style={styles.hint}>Loading...</p>;
  if (error) return <p style={{ ...styles.hint, color: '#ef9a9a' }}>{error}</p>;
  if (filtered.length === 0) return (
    <p style={styles.hint}>{searchQuery ? 'No results.' : 'No saved chats yet.'}</p>
  );

  return (
    <div style={styles.list}>
      {filtered.map(s => (
        <div key={s.session_id} style={styles.item} onClick={() => handleOpen(s)} role="button" tabIndex={0}
          onKeyDown={e => e.key === 'Enter' && handleOpen(s)}>
          <div style={styles.itemLeft}>
            <span style={styles.roleIcon}>{ROLE_ICONS[s.session_role] || '👤'}</span>
            <div>
              <div style={styles.itemTitle}>{s.title || `Session ${s.session_id}`}</div>
              <div style={styles.itemMeta}>{s.query_count} queries · {new Date(s.started_at).toLocaleDateString()}</div>
              {s.preview && <div style={styles.itemPreview}>"{s.preview.slice(0, 50)}..."</div>}
            </div>
          </div>
          <button style={styles.removeBtn} onClick={e => handleRemove(e, s.session_id)} title="Remove" aria-label="Remove saved chat">✕</button>
        </div>
      ))}
    </div>
  );
}

const styles = {
  list:        { display: 'flex', flexDirection: 'column', gap: 4 },
  item:        { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', padding: '10px 8px', borderRadius: 6, cursor: 'pointer', background: '#0f3460', marginBottom: 4 },
  itemLeft:    { display: 'flex', gap: 8, flex: 1, minWidth: 0 },
  roleIcon:    { fontSize: 18, flexShrink: 0, marginTop: 1 },
  itemTitle:   { color: '#e8eaf6', fontSize: 12, fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 160 },
  itemMeta:    { color: '#7986cb', fontSize: 11, marginTop: 2 },
  itemPreview: { color: '#9fa8da', fontSize: 11, fontStyle: 'italic', marginTop: 2, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 160 },
  removeBtn:   { background: 'none', border: 'none', color: '#7986cb', cursor: 'pointer', fontSize: 12, flexShrink: 0, padding: '0 2px' },
  hint:        { color: '#7986cb', fontSize: 12, textAlign: 'center', marginTop: 20 }
};
