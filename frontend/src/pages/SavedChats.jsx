import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { getSavedSessions, unsaveSession, renameSession, getChatHistory } from '../services/api';
import { isAuthenticated } from '../services/auth';

const ROLE_ICONS  = { citizen: '👤', law_student: '🎓', professional_lawyer: '⚖️' };
const ROLE_LABELS = { citizen: 'Citizen', law_student: 'Law Student', professional_lawyer: 'Professional Lawyer' };

export default function SavedChats() {
  const [sessions, setSessions]     = useState([]);
  const [loading, setLoading]       = useState(true);
  const [loadError, setLoadError]   = useState(null);
  const [modal, setModal]           = useState(null);   // { session, queries }
  const [modalLoading, setModalLoading] = useState(false);
  const [editing, setEditing]       = useState(null);
  const [editTitle, setEditTitle]   = useState('');
  const modalRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!isAuthenticated()) { navigate('/login'); return; }
    load();
  }, []);

  // Close modal on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') setModal(null); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  const load = async () => {
    setLoading(true);
    setLoadError(null);
    try { const r = await getSavedSessions(); setSessions(r.data); }
    catch { setLoadError('Failed to load saved sessions. Please try again.'); }
    setLoading(false);
  };

  const handleOpen = async (sess) => {
    setModal({ session: sess, queries: null });
    setModalLoading(true);
    try {
      const r = await getChatHistory(sess.session_id);
      setModal({ session: sess, queries: r.data.queries || [] });
    } catch {
      setModal({ session: sess, queries: [] });
    } finally {
      setModalLoading(false);
    }
  };

  const handleUnsave = async (id, e) => {
    e.stopPropagation();
    if (!window.confirm('Remove this session?')) return;
    try {
      await unsaveSession(id);
      setSessions(prev => prev.filter(s => s.session_id !== id));
      if (modal?.session?.session_id === id) setModal(null);
    } catch {
      alert('Failed to remove session. Please try again.');
    }
  };

  const handleRename = async (id) => {
    if (!editTitle.trim()) return;
    try {
      await renameSession(id, editTitle.trim());
      setSessions(prev => prev.map(s => s.session_id === id ? { ...s, title: editTitle.trim() } : s));
      if (modal) setModal(prev => ({ ...prev, session: { ...prev.session, title: editTitle.trim() } }));
      setEditing(null);
    } catch {
      alert('Failed to rename session. Please try again.');
    }
  };

  const handleResume = (id, role) => {
    sessionStorage.setItem('session_role', role || 'citizen');
    sessionStorage.setItem('resume_session_id', id);
    navigate('/chat');
  };

  if (loading) return <div style={s.loading}>Loading...</div>;
  if (loadError) return <div style={{ ...s.loading, color: '#ef9a9a' }}>{loadError}</div>;

  return (
    <div style={s.page}>
      <div style={s.container}>
        {/* Header */}
        <div style={s.header}>
          <h2 style={s.title}>📚 Saved References</h2>
          <button style={s.newBtn} onClick={() => navigate('/select-role')}>+ New Chat</button>
        </div>

        {/* Empty state */}
        {sessions.length === 0 ? (
          <div style={s.empty}>
            <div style={{ fontSize: 40, marginBottom: 12 }}>📭</div>
            <p style={{ color: '#9fa8da', fontSize: 15, margin: 0 }}>No saved sessions yet.</p>
            <p style={{ color: '#7986cb', fontSize: 13, marginTop: 6 }}>Chats are saved automatically when you start a conversation.</p>
          </div>
        ) : (
          <div style={s.list}>
            {sessions.map(sess => (
              <div key={sess.session_id} style={s.card} onClick={() => handleOpen(sess)} role="button" tabIndex={0}
                onKeyDown={e => e.key === 'Enter' && handleOpen(sess)}>
                {/* Role icon */}
                <span style={s.roleIcon}>{ROLE_ICONS[sess.session_role] || '👤'}</span>

                {/* Info */}
                <div style={s.cardInfo}>
                  {editing === sess.session_id ? (
                    <div style={s.editRow} onClick={e => e.stopPropagation()}>
                      <input style={s.editInput} value={editTitle}
                        onChange={e => setEditTitle(e.target.value)}
                        onKeyDown={e => { if (e.key === 'Enter') handleRename(sess.session_id); if (e.key === 'Escape') setEditing(null); }}
                        autoFocus />
                      <button style={s.saveEditBtn} onClick={() => handleRename(sess.session_id)}>Save</button>
                      <button style={s.cancelBtn} onClick={() => setEditing(null)}>✕</button>
                    </div>
                  ) : (
                    <div style={s.cardTitle}>{sess.title || `Session ${sess.session_id}`}</div>
                  )}
                  <div style={s.cardMeta}>
                    <span style={s.rolePill}>{ROLE_LABELS[sess.session_role] || 'Citizen'}</span>
                    <span style={s.metaDot}>·</span>
                    <span>{sess.query_count} {sess.query_count === 1 ? 'query' : 'queries'}</span>
                    <span style={s.metaDot}>·</span>
                    <span>{new Date(sess.started_at).toLocaleDateString()}</span>
                  </div>
                  {sess.preview && <p style={s.preview}>"{sess.preview.slice(0, 90)}"</p>}
                </div>

                {/* Actions */}
                <div style={s.cardActions} onClick={e => e.stopPropagation()}>
                  <button style={s.iconBtn} title="Rename"
                    onClick={() => { setEditing(sess.session_id); setEditTitle(sess.title || ''); }}>✏️</button>
                  <button style={s.iconBtn} title="Resume"
                    onClick={() => handleResume(sess.session_id, sess.session_role)}>▶</button>
                  <button style={{ ...s.iconBtn, color: '#ef9a9a' }} title="Remove"
                    onClick={(e) => handleUnsave(sess.session_id, e)}>🗑</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ── Background modal ── */}
      {modal && (
        <div style={s.overlay} onClick={() => setModal(null)} aria-modal="true" role="dialog">
          <div style={s.modalBox} ref={modalRef} onClick={e => e.stopPropagation()}>
            {/* Modal header */}
            <div style={s.modalHeader}>
              <div style={s.modalHeaderLeft}>
                <span style={s.modalRoleIcon}>{ROLE_ICONS[modal.session.session_role] || '👤'}</span>
                <div>
                  <div style={s.modalTitle}>{modal.session.title || `Session ${modal.session.session_id}`}</div>
                  <div style={s.modalMeta}>
                    {ROLE_LABELS[modal.session.session_role]} · {modal.session.query_count} queries · {new Date(modal.session.started_at).toLocaleDateString()}
                  </div>
                </div>
              </div>
              <div style={s.modalHeaderRight}>
                <button style={s.resumeBtn} onClick={() => handleResume(modal.session.session_id, modal.session.session_role)}>
                  ▶ Resume
                </button>
                <button style={s.closeBtn} onClick={() => setModal(null)} aria-label="Close">✕</button>
              </div>
            </div>

            {/* Transcript */}
            <div style={s.transcript}>
              {modalLoading ? (
                <div style={s.transcriptLoading}>
                  <span style={s.dot} /><span style={{ ...s.dot, animationDelay: '0.2s' }} /><span style={{ ...s.dot, animationDelay: '0.4s' }} />
                </div>
              ) : !modal.queries || modal.queries.length === 0 ? (
                <div style={s.noHistory}>No messages in this session.</div>
              ) : (
                modal.queries.map((q, i) => (
                  <div key={i} style={s.turn}>
                    {q.query_text && (
                      <div style={s.userRow}>
                        <span style={s.msgLabel}>You</span>
                        <div style={s.userBubble}>{q.query_text}</div>
                      </div>
                    )}
                    <div style={s.botRow}>
                      <span style={s.msgLabel}>⚖️ Assistant</span>
                      <div style={s.botBubble}>
                        <p style={s.msgText}>{q.response_summary}</p>
                        {q.citations && q.citations !== '[]' && (
                          <div style={s.citationWrap}>
                            {(() => {
                              try {
                                const parsed = JSON.parse(q.citations.replace(/'/g, '"'));
                                return parsed.map((c, ci) => (
                                  <span key={ci} style={s.citationTag}>📖 {c.article || c}</span>
                                ));
                              } catch { return null; }
                            })()}
                          </div>
                        )}
                        {q.rating === 1  && <span style={s.ratingTag}>👍 Helpful</span>}
                        {q.rating === -1 && <span style={s.ratingTag}>👎 Not helpful</span>}
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Dot animation */}
      <style>{`
        @keyframes bounce {
          0%,80%,100%{transform:translateY(0);opacity:.4}
          40%{transform:translateY(-6px);opacity:1}
        }
      `}</style>
    </div>
  );
}

const s = {
  // Page
  page:      { background: '#212121', flex: 1, padding: '20px 12px', overflowY: 'auto' },
  container: { maxWidth: 760, margin: '0 auto' },
  header:    { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 10 },
  title:     { color: '#e8eaf6', margin: 0, fontSize: 'clamp(16px,3vw,20px)' },
  newBtn:    { background: '#3949ab', color: '#fff', border: 'none', padding: '8px 16px', borderRadius: 6, cursor: 'pointer', fontSize: 13 },
  loading:   { textAlign: 'center', padding: 60, color: '#7986cb', background: '#212121', flex: 1 },
  empty:     { textAlign: 'center', padding: '60px 20px', background: '#2f2f2f', borderRadius: 12 },
  list:      { display: 'flex', flexDirection: 'column', gap: 10 },

  // Card
  card:       { display: 'flex', alignItems: 'flex-start', gap: 12, background: '#2f2f2f', borderRadius: 10, padding: '14px 16px', border: '1px solid #3a3a5e', cursor: 'pointer', transition: 'border-color 0.15s' },
  roleIcon:   { fontSize: 26, flexShrink: 0, marginTop: 2 },
  cardInfo:   { flex: 1, minWidth: 0 },
  cardTitle:  { color: '#e8eaf6', fontWeight: 600, fontSize: 14, wordBreak: 'break-word', marginBottom: 4 },
  cardMeta:   { display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap', fontSize: 12, color: '#7986cb' },
  rolePill:   { background: '#1a1a2e', color: '#9fa8da', padding: '1px 8px', borderRadius: 10, fontSize: 11, border: '1px solid #3a3a5e' },
  metaDot:    { color: '#3a3a5e' },
  preview:    { fontSize: 12, color: '#9fa8da', fontStyle: 'italic', margin: '6px 0 0', wordBreak: 'break-word' },
  cardActions:{ display: 'flex', gap: 4, flexShrink: 0 },
  iconBtn:    { background: 'none', border: 'none', cursor: 'pointer', fontSize: 15, padding: '4px 6px', color: '#7986cb', borderRadius: 6 },
  editRow:    { display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', marginBottom: 4 },
  editInput:  { padding: '4px 8px', background: '#1a1a2e', border: '1px solid #3949ab', borderRadius: 4, fontSize: 13, color: '#e8eaf6', flex: 1, minWidth: 120 },
  saveEditBtn:{ background: '#3949ab', color: '#fff', border: 'none', padding: '4px 10px', borderRadius: 4, cursor: 'pointer', fontSize: 12 },
  cancelBtn:  { background: 'none', border: '1px solid #3a3a5e', color: '#9fa8da', padding: '4px 8px', borderRadius: 4, cursor: 'pointer', fontSize: 12 },

  // Modal overlay
  overlay: {
    position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    zIndex: 500, padding: 16, backdropFilter: 'blur(4px)'
  },
  modalBox: {
    background: '#1e1e2e', borderRadius: 14, width: '100%', maxWidth: 680,
    maxHeight: '85vh', display: 'flex', flexDirection: 'column',
    border: '1px solid #3a3a5e', boxShadow: '0 24px 64px rgba(0,0,0,0.6)',
    overflow: 'hidden'
  },

  // Modal header
  modalHeader: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '16px 20px', borderBottom: '1px solid #3a3a5e',
    background: '#16213e', flexShrink: 0, gap: 12, flexWrap: 'wrap'
  },
  modalHeaderLeft:  { display: 'flex', alignItems: 'center', gap: 12, flex: 1, minWidth: 0 },
  modalRoleIcon:    { fontSize: 28, flexShrink: 0 },
  modalTitle:       { color: '#e8eaf6', fontWeight: 700, fontSize: 15, wordBreak: 'break-word' },
  modalMeta:        { color: '#7986cb', fontSize: 12, marginTop: 2 },
  modalHeaderRight: { display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 },
  resumeBtn: { background: '#3949ab', color: '#fff', border: 'none', padding: '6px 14px', borderRadius: 6, cursor: 'pointer', fontSize: 13 },
  closeBtn:  { background: 'none', border: '1px solid #3a3a5e', color: '#9fa8da', width: 32, height: 32, borderRadius: 6, cursor: 'pointer', fontSize: 16, display: 'flex', alignItems: 'center', justifyContent: 'center' },

  // Transcript
  transcript: { flex: 1, overflowY: 'auto', padding: '20px', display: 'flex', flexDirection: 'column', gap: 20, scrollbarWidth: 'thin', scrollbarColor: '#3a3a5e transparent' },
  transcriptLoading: { display: 'flex', gap: 6, justifyContent: 'center', padding: 40 },
  dot: { width: 8, height: 8, borderRadius: '50%', background: '#7986cb', display: 'inline-block', animation: 'bounce 1.2s infinite ease-in-out' },
  noHistory: { textAlign: 'center', color: '#7986cb', fontSize: 14, padding: 40 },
  turn:      { display: 'flex', flexDirection: 'column', gap: 10 },
  userRow:   { display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 4 },
  botRow:    { display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 4 },
  msgLabel:  { fontSize: 10, color: '#7986cb', textTransform: 'uppercase', letterSpacing: 1 },
  userBubble:{ background: '#3949ab', color: '#fff', padding: '10px 14px', borderRadius: '14px 14px 2px 14px', fontSize: 14, lineHeight: 1.6, maxWidth: '80%', wordBreak: 'break-word' },
  botBubble: { background: '#2f2f2f', color: '#ececec', padding: '12px 16px', borderRadius: '14px 14px 14px 2px', fontSize: 14, lineHeight: 1.6, maxWidth: '90%', wordBreak: 'break-word' },
  msgText:   { margin: 0, whiteSpace: 'pre-wrap' },
  citationWrap: { display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 },
  citationTag:  { background: '#1a1a2e', color: '#9fa8da', padding: '3px 10px', borderRadius: 10, fontSize: 11, border: '1px solid #3a3a5e' },
  ratingTag:    { fontSize: 11, color: '#7986cb', marginTop: 8, display: 'block' },
};
