import { useState, useRef, useEffect } from 'react';
import { sendQuery, rateResponse, escalate, saveSession } from '../services/api';
import { isAuthenticated } from '../services/auth';
import { useNavigate } from 'react-router-dom';
import RoleResponse from '../components/RoleResponse';
import SuggestedQuestions from '../components/SuggestedQuestions';
import { useTheme } from '../context/ThemeContext';

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(() => {
    const resume = sessionStorage.getItem('resume_session_id');
    if (resume) { sessionStorage.removeItem('resume_session_id'); return parseInt(resume); }
    return null;
  });
  const [queriesLeft, setQueriesLeft] = useState(null);
  const [escalated, setEscalated] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const autoSavedRef = useRef(false);
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);
  const navigate = useNavigate();

  const sessionRole = sessionStorage.getItem('session_role') || 'citizen';
  const { theme } = useTheme();
  const roleLabels = {
    citizen: '👤 Citizen',
    law_student: '🎓 Law Student',
    professional_lawyer: '⚖️ Legal Professional'
  };
  const roleLabel = roleLabels[sessionRole] || '👤 Citizen';

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Auto-resize textarea
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
  }, [input]);

  const autoSave = async (sid, firstQuery) => {
    if (!isAuthenticated() || autoSavedRef.current) return;
    autoSavedRef.current = true;
    try {
      const title = firstQuery.slice(0, 80) + (firstQuery.length > 80 ? '...' : '');
      await saveSession(sid, title);
    } catch { /* silent */ }
  };

  const handleSend = async (queryOverride) => {
    const query = (queryOverride || input).trim();
    if (!query || loading) return;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', text: query }]);
    setLoading(true);

    try {
      const res = await sendQuery({ query, session_id: sessionId, session_role: sessionRole });
      const data = res.data;
      setSessionId(data.session_id);
      if (data.queries_remaining !== null) setQueriesLeft(data.queries_remaining);
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: data.answer,
        citations: data.citations,
        queryId: data.query_id,
      }]);
      autoSave(data.session_id, query);
    } catch (err) {
      if (err.response?.data?.require_registration) {
        setMessages(prev => [...prev, {
          role: 'assistant',
          text: 'You have reached the guest query limit. Please register for unlimited access.',
          isLimit: true
        }]);
      } else {
        setMessages(prev => [...prev, { role: 'assistant', text: 'Something went wrong. Please try again.' }]);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleRate = async (queryId, rating) => {
    try {
      await rateResponse({ query_id: queryId, rating });
      setMessages(prev => prev.map(m => m.queryId === queryId ? { ...m, rated: rating } : m));
    } catch { /* silent */ }
  };

  const handleEscalate = async () => {
    if (escalated || !sessionId) return;
    try {
      await escalate({ session_id: sessionId, legal_topic: 'General' });
      setEscalated(true);
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: '📞 You can contact:\n• Rwanda Bar Association: +250 788 300 000 — rba.org.rw\n• Legal Aid Forum Rwanda: +250 788 200 000 — legalaidforum.org.rw'
      }]);
    } catch { /* silent */ }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
    if (e.key === 'Escape') setShowSuggestions(false);
  };

  const handleSelectSuggestion = (q) => {
    setShowSuggestions(false);
    setInput('');
    handleSend(q);
  };
  const isEmpty = messages.length === 0;

  return (
    <div style={{ ...s.page, background: theme.bg }}>

      {isEmpty && (
        <div style={s.emptyState}>
          <div style={s.emptyIcon}>⚖️</div>
          <h2 style={{ ...s.emptyTitle, color: theme.text }}>Rwanda Legal Assistant</h2>
          <p style={{ ...s.emptySubtitle, color: theme.textMuted }}>Ask anything about Rwandan law — GBV, family law, rights, penalties.</p>
          <div style={{ ...s.rolePill, background: theme.bgCard, color: theme.textMuted, border: `1px solid ${theme.border}` }}>{roleLabel}</div>
        </div>
      )}

      {/* ── Messages ── */}
      {!isEmpty && (
        <div style={s.messages}>          {messages.map((msg, i) => (
            <div key={i} style={msg.role === 'user' ? s.userRow : s.botRow}>
              {msg.role === 'assistant' && <div style={{ ...s.botAvatar, background: theme.bgCard, border: `1px solid ${theme.border}` }}>⚖️</div>}
              <div style={msg.role === 'user'
                ? { ...s.userBubble, background: theme.userBubble, color: theme.userText }
                : { ...s.botBubble,  background: theme.botBubble,  color: theme.botText }
              }>
                {msg.role === 'user'
                  ? <p style={s.msgText}>{msg.text}</p>
                  : <RoleResponse text={msg.text} role={sessionRole} />
                }

                {/* Citations */}
                {msg.citations?.length > 0 && (
                  <div style={s.citations}>
                    {msg.citations.map((c, j) => (
                      <span key={j} style={{ ...s.citation, background: theme.bgCard, color: theme.textMuted, border: `1px solid ${theme.border}` }}>📖 {c.article}</span>
                    ))}
                  </div>
                )}

                {/* Register prompt */}
                {msg.isLimit && (
                  <button style={s.registerBtn} onClick={() => navigate('/register')}>
                    Register for free →
                  </button>
                )}

                {/* Rating */}
                {msg.queryId && !msg.rated && (
                  <div style={s.ratingRow}>
                    <button style={s.rateBtn} onClick={() => handleRate(msg.queryId, 1)} aria-label="Helpful">👍</button>
                    <button style={s.rateBtn} onClick={() => handleRate(msg.queryId, -1)} aria-label="Not helpful">👎</button>
                    {!escalated && (
                      <button style={s.escalateBtn} onClick={handleEscalate}>
                        🧑‍⚖️ Speak to a lawyer
                      </button>
                    )}
                  </div>
                )}
                {msg.rated && <span style={s.ratedText}>{msg.rated === 1 ? '👍 Helpful' : '👎 Not helpful'}</span>}
              </div>
            </div>
          ))}

          {/* Thinking indicator */}
          {loading && (
            <div style={s.botRow}>
              <div style={s.botAvatar}>⚖️</div>
              <div style={s.botBubble}>
                <span style={s.thinking}>
                  <span style={s.dot} />
                  <span style={{ ...s.dot, animationDelay: '0.2s' }} />
                  <span style={{ ...s.dot, animationDelay: '0.4s' }} />
                </span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      )}

      {/* ── Floating input bar ── */}
      <div style={{ ...s.inputWrap, background: `linear-gradient(transparent, ${theme.bg} 40%)` }}>
        {/* Guest limit notice */}
        {!isAuthenticated() && queriesLeft !== null && queriesLeft <= 1 && (
          <div style={s.limitBar}>
            {queriesLeft === 0
              ? <>You are out of free queries. <button style={s.upgradeBtn} onClick={() => navigate('/register')}>Register free</button></>
              : `${queriesLeft} free quer${queriesLeft === 1 ? 'y' : 'ies'} remaining`
            }
          </div>
        )}

        <div style={{ position: 'relative' }}>
          {/* Suggestions dropdown */}
          {showSuggestions && (
            <SuggestedQuestions
              sessionRole={sessionRole}
              query={input}
              onSelect={handleSelectSuggestion}
            />
          )}

          <div style={{ ...s.inputBox, background: theme.bgInput, border: `1px solid ${theme.inputBorder}` }}>
            <button style={{ ...s.plusBtn, background: theme.border, color: theme.text }} title="New chat"
              onClick={() => { setMessages([]); setSessionId(null); autoSavedRef.current = false; setShowSuggestions(false); }}
              aria-label="New chat">＋</button>

            <textarea
              ref={textareaRef}
              style={{ ...s.textarea, color: theme.text }}
              value={input}
              onChange={e => { setInput(e.target.value); setShowSuggestions(e.target.value.trim().length >= 2); }}
              onKeyDown={handleKeyDown}
              onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
              onFocus={() => input.trim().length >= 2 && setShowSuggestions(true)}
              placeholder="Ask a legal question..."
              rows={1}
              maxLength={1000}
              aria-label="Legal query input"
              aria-autocomplete="list"
            />

            <div style={s.inputRight}>
              <span style={{ ...s.roleTag, color: theme.textFaint }}>{roleLabel.split(' ').slice(1).join(' ')}</span>
              <button
                style={{ ...s.sendBtn, ...(input.trim() ? s.sendBtnActive : {}) }}
                onClick={() => { setShowSuggestions(false); handleSend(); }}
                disabled={loading || !input.trim()}
                aria-label="Send">↑</button>
            </div>
          </div>
        </div>
      </div>

      {/* Dot animation keyframes */}
      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
          40% { transform: translateY(-6px); opacity: 1; }
        }
      `}</style>
    </div>
  );
}

const s = {
  page: {
    flex: 1, display: 'flex', flexDirection: 'column',
    position: 'relative', overflow: 'hidden'
  },

  // Empty state
  emptyState: {
    flex: 1, display: 'flex', flexDirection: 'column',
    alignItems: 'center', justifyContent: 'center',
    gap: 12, padding: '0 24px', marginBottom: 120
  },
  emptyIcon:     { fontSize: 48 },
  emptyTitle:    { color: '#ececec', fontSize: 24, fontWeight: 600, margin: 0 },
  emptySubtitle: { color: '#8e8ea0', fontSize: 15, margin: 0, textAlign: 'center', maxWidth: 480 },
  rolePill:      { background: '#2f2f2f', color: '#9fa8da', padding: '6px 16px', borderRadius: 20, fontSize: 13, border: '1px solid #3a3a5e' },

  // Messages
  messages: {
    flex: 1, overflowY: 'auto', padding: '24px 0 160px',
    display: 'flex', flexDirection: 'column', gap: 24,
    scrollbarWidth: 'thin', scrollbarColor: '#3a3a3a transparent'
  },
  userRow: { display: 'flex', justifyContent: 'flex-end', padding: '0 24px' },
  botRow:  { display: 'flex', alignItems: 'flex-start', gap: 12, padding: '0 24px', maxWidth: 780, width: '100%', margin: '0 auto', boxSizing: 'border-box' },
  botAvatar: {
    width: 32, height: 32, borderRadius: '50%',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 16, flexShrink: 0, marginTop: 2
  },
  userBubble: {
    background: '#2f2f2f', color: '#ececec',
    padding: '12px 16px', borderRadius: 18, maxWidth: '75%',
    fontSize: 14, lineHeight: 1.6
  },
  botBubble: {
    flex: 1, color: '#ececec',
    padding: '4px 0', fontSize: 14, lineHeight: 1.7
  },
  msgText:  { margin: 0, whiteSpace: 'pre-wrap' },
  citations: { marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 6 },
  citation:  { background: '#2f2f2f', color: '#9fa8da', padding: '3px 10px', borderRadius: 12, fontSize: 12, border: '1px solid #3a3a5e' },
  ratingRow: { display: 'flex', alignItems: 'center', gap: 8, marginTop: 10 },
  rateBtn:   { background: 'none', border: 'none', cursor: 'pointer', fontSize: 15, color: '#8e8ea0', padding: '2px 4px' },
  ratedText: { fontSize: 12, color: '#8e8ea0', marginTop: 8, display: 'block' },
  escalateBtn: {
    background: 'none', border: '1px solid #3a3a5e', color: '#9fa8da',
    padding: '3px 10px', borderRadius: 12, cursor: 'pointer', fontSize: 12, marginLeft: 4
  },
  registerBtn: {
    marginTop: 10, background: '#3949ab', color: '#fff',
    border: 'none', padding: '6px 14px', borderRadius: 8, cursor: 'pointer', fontSize: 13
  },

  // Thinking dots
  thinking: { display: 'flex', gap: 4, alignItems: 'center', padding: '8px 0' },
  dot: {
    width: 7, height: 7, borderRadius: '50%', background: '#8e8ea0',
    display: 'inline-block',
    animation: 'bounce 1.2s infinite ease-in-out'
  },

  // Input bar
  inputWrap: {
    position: 'absolute', bottom: 0, left: 0, right: 0,
    padding: '0 16px 20px',
  },
  limitBar: {
    textAlign: 'center', fontSize: 13, color: '#8e8ea0',
    padding: '8px 0 6px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8
  },
  upgradeBtn: {
    background: 'none', border: 'none', color: '#9fa8da',
    cursor: 'pointer', fontSize: 13, textDecoration: 'underline', padding: 0
  },
  inputBox: {
    display: 'flex', alignItems: 'flex-end', gap: 8,
    background: '#2f2f2f', border: '1px solid #3a3a5e',
    borderRadius: 16, padding: '10px 12px',
    maxWidth: 760, margin: '0 auto',
    boxShadow: '0 4px 24px rgba(0,0,0,0.4)'
  },
  plusBtn: {
    width: 32, height: 32, borderRadius: '50%',
    border: 'none', fontSize: 20, cursor: 'pointer',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    flexShrink: 0, marginBottom: 2, lineHeight: 1
  },
  textarea: {
    flex: 1, background: 'transparent', border: 'none', outline: 'none',
    color: '#ececec', fontSize: 15, resize: 'none', lineHeight: 1.5,
    fontFamily: 'inherit', padding: '4px 0', minHeight: 24, maxHeight: 160,
    overflowY: 'auto'
  },
  inputRight: { display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0, marginBottom: 2 },
  roleTag:    { color: '#8e8ea0', fontSize: 12, whiteSpace: 'nowrap' },
  sendBtn: {
    width: 32, height: 32, borderRadius: '50%',
    background: '#3a3a5e', border: 'none', color: '#8e8ea0',
    fontSize: 16, cursor: 'not-allowed', display: 'flex',
    alignItems: 'center', justifyContent: 'center', transition: 'all 0.15s'
  },
  sendBtnActive: {
    background: '#c2410c', color: '#fff', cursor: 'pointer'
  }
};
