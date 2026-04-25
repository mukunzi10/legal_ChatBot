import { useState, useRef, useEffect } from 'react';
import { sendQuery, rateResponse, escalate, saveSession } from '../services/api';
import { isAuthenticated } from '../services/auth';
import { useNavigate } from 'react-router-dom';
import RoleResponse from '../components/RoleResponse';
import SuggestedQuestions from '../components/SuggestedQuestions';
import DomainBadge from '../components/DomainBadge';
import CaseCard from '../components/CaseCard';
import DocumentAnalyzer from '../components/DocumentAnalyzer';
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
  const [lastDomain, setLastDomain] = useState(null);
  const [showDocAnalyzer, setShowDocAnalyzer] = useState(false);
  const [activeCitation, setActiveCitation] = useState(null); // {citation, article}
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
    try {
      // Check if this is a guest session by checking if we have a user
      const user = JSON.parse(localStorage.getItem('user') || 'null');
      if (!user) return; // Don't auto-save for guests
      
      autoSavedRef.current = true;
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
      if (data.domain) setLastDomain(data.domain);
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: data.answer,
        citations: data.citations,
        cases: data.cases || [],
        domain: data.domain,
        domainLabel: data.domain_label,
        queryId: data.query_id,
        source: data.source,
      }]);
      
      // Only auto-save for authenticated users with non-guest sessions
      if (isAuthenticated() && !data.is_guest) {
        autoSave(data.session_id, query);
      }
    } catch (err) {
      if (err.response?.status === 403 || err.response?.data?.require_registration) {
        setMessages(prev => [...prev, {
          role: 'assistant',
          text: '⚠️ You have reached the guest query limit (3 queries).\n\nRegister for free to get unlimited access to legal information!',
          isLimit: true
        }]);
      } else if (err.code === 'ERR_NETWORK' || err.message.includes('Network Error')) {
        setMessages(prev => [...prev, {
          role: 'assistant',
          text: '❌ Connection error. Please check:\n\n• Is the backend server running?\n• Check your internet connection\n• Try refreshing the page\n\nIf the problem persists, contact support.'
        }]);
      } else {
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          text: '❌ Sorry, something went wrong. Please try again or rephrase your question.\n\nIf this keeps happening, please contact support.' 
        }]);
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
      await escalate({ session_id: sessionId, legal_topic: 'General', legal_domain: lastDomain });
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

  // Dynamic styles based on theme
  const s = makeStyles(theme);

  return (
    <div style={{ ...s.page, background: theme.bg }}>

      {/* Document Analyzer panel */}
      {showDocAnalyzer && (
        <DocumentAnalyzer
          sessionRole={sessionRole}
          onClose={() => setShowDocAnalyzer(false)}
        />
      )}

      {isEmpty && (
        <div style={s.emptyState}>
          <div style={s.emptyIcon}>⚖️</div>
          <h2 style={{ ...s.emptyTitle, color: theme.text }}>Rwanda Legal Assistant</h2>
          <p style={{ ...s.emptySubtitle, color: theme.textMuted }}>
            Powered by trained AI — 271 law articles, 85.71% accuracy. Ask about family law, criminal law, land rights, GBV, and more.
          </p>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', justifyContent: 'center', marginTop: 4 }}>
            <div style={{ ...s.rolePill, background: theme.bgCard, color: theme.textMuted, border: `1px solid ${theme.border}` }}>{roleLabel}</div>
            <div style={{ ...s.rolePill, background: '#1a2e1a', color: '#4caf50', border: '1px solid #2e4a2e', fontSize: 12 }}>🤖 Trained Model Active</div>
          </div>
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
                  : <>
                      {msg.domain && <DomainBadge domain={msg.domain} domainLabel={msg.domainLabel} />}
                      {msg.source === 'trained_model' && (
                        <span style={s.modelBadge}>🤖 Trained Model</span>
                      )}
                      <RoleResponse text={msg.text} role={sessionRole} />
                    </>
                }

                {/* Citations */}
                {msg.citations?.length > 0 && (
                  <div style={s.citations}>
                    <div style={s.citationsHeader}>📚 Legal References ({msg.citations.length}):</div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
                      {msg.citations.map((c, j) => (
                        <button
                          key={j}
                          onClick={() => setActiveCitation(c)}
                          style={{ ...s.citation, background: theme.bgCard, color: theme.accent, border: `1px solid ${theme.border}`, cursor: 'pointer', textAlign: 'left' }}
                          title="Click to view full article"
                        >
                          📖 {c.article || c.article_number
                            ? `${c.article || ('Art. ' + c.article_number)}${c.title ? ' — ' + c.title : ''}`
                            : c.citation_text}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Judicial cases (law_student / professional_lawyer only) */}
                {msg.cases?.length > 0 && (
                  <div style={s.casesSection}>
                    <div style={s.casesLabel}>📚 Related Cases</div>
                    {msg.cases.map((c, j) => <CaseCard key={j} caseData={c} />)}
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
              <div style={{ ...s.botAvatar, background: theme.bgCard, border: `1px solid ${theme.border}` }}>⚖️</div>
              <div style={{ ...s.botBubble, background: theme.botBubble }}>
                <span style={s.thinkingText}>Searching legal database</span>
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

            {/* Document analysis button — law_student and professional_lawyer only */}
            {isAuthenticated() && (sessionRole === 'law_student' || sessionRole === 'professional_lawyer') && (
              <button
                style={{ ...s.docBtn, background: theme.border, color: theme.text }}
                title="Analyze a legal document"
                onClick={() => setShowDocAnalyzer(true)}
                aria-label="Analyze document"
              >📂</button>
            )}

            <textarea
              ref={textareaRef}
              style={{ ...s.textarea, color: theme.text }}
              value={input}
              onChange={e => { setInput(e.target.value); setShowSuggestions(e.target.value.trim().length >= 2); }}
              onKeyDown={handleKeyDown}
              onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
              onFocus={() => input.trim().length >= 2 && setShowSuggestions(true)}
              placeholder="Ask me anything about Rwandan law... (e.g., 'What is the penalty for theft?')"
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

      {/* Citation detail popup */}
      {activeCitation && (
        <CitationPopup
          citation={activeCitation}
          theme={theme}
          onClose={() => setActiveCitation(null)}
        />
      )}
    </div>
  );
}

// Dynamic styles — fully theme-aware for light and dark mode
function makeStyles(t) {
  const isDark = t.bg !== '#f5f5f0';
  return {
    page: { flex: 1, display: 'flex', flexDirection: 'column', position: 'relative', overflow: 'hidden' },

    // Empty state
    emptyState:    { flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16, padding: '0 24px', marginBottom: 120 },
    emptyIcon:     { fontSize: 56, marginBottom: 8 },
    emptyTitle:    { color: t.text, fontSize: 26, fontWeight: 600, margin: 0 },
    emptySubtitle: { color: t.textMuted, fontSize: 16, margin: 0, textAlign: 'center', maxWidth: 520, lineHeight: 1.5 },
    rolePill:      { padding: '8px 18px', borderRadius: 20, fontSize: 14, marginTop: 8 },

    // Messages
    messages: { flex: 1, overflowY: 'auto', padding: '24px 0 160px', display: 'flex', flexDirection: 'column', gap: 24, scrollbarWidth: 'thin', scrollbarColor: `${t.border} transparent` },
    userRow:  { display: 'flex', justifyContent: 'flex-end', padding: '0 24px' },
    botRow:   { display: 'flex', alignItems: 'flex-start', gap: 12, padding: '0 24px', maxWidth: 780, width: '100%', margin: '0 auto', boxSizing: 'border-box' },
    botAvatar: { width: 32, height: 32, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, flexShrink: 0, marginTop: 2 },

    userBubble: { background: t.userBubble, color: t.userText, padding: '12px 16px', borderRadius: 18, maxWidth: '75%', fontSize: 14, lineHeight: 1.6 },
    botBubble:  { flex: 1, color: t.botText, padding: '4px 0', fontSize: 14, lineHeight: 1.7 },
    msgText:    { margin: 0, whiteSpace: 'pre-wrap', color: t.userText },

    casesSection:    { marginTop: 10 },
    casesLabel:      { fontSize: 11, color: t.accent, textTransform: 'uppercase', letterSpacing: 0.8, marginBottom: 4 },
    citations:       { marginTop: 12, display: 'flex', flexDirection: 'column', gap: 8 },
    citationsHeader: { fontSize: 12, color: t.accent, fontWeight: 600, marginBottom: 4 },
    citation:        { background: t.bgCard, color: t.textMuted, padding: '6px 12px', borderRadius: 8, fontSize: 12, border: `1px solid ${t.border}`, display: 'inline-block', marginRight: 6, marginBottom: 4, cursor: 'default' },
    modelBadge:      { display: 'inline-block', background: isDark ? '#1a2e1a' : '#e8f5e9', color: '#2e7d32', border: '1px solid #a5d6a7', borderRadius: 10, fontSize: 11, padding: '2px 8px', marginBottom: 6 },

    ratingRow:   { display: 'flex', alignItems: 'center', gap: 8, marginTop: 10 },
    rateBtn:     { background: 'none', border: 'none', cursor: 'pointer', fontSize: 15, color: t.textMuted, padding: '2px 4px' },
    ratedText:   { fontSize: 12, color: t.textMuted, marginTop: 8, display: 'block' },
    escalateBtn: { background: 'none', border: `1px solid ${t.border}`, color: t.textMuted, padding: '3px 10px', borderRadius: 12, cursor: 'pointer', fontSize: 12, marginLeft: 4 },
    registerBtn: { marginTop: 10, background: t.accent, color: '#fff', border: 'none', padding: '6px 14px', borderRadius: 8, cursor: 'pointer', fontSize: 13 },

    // Thinking dots
    thinking:     { display: 'flex', gap: 4, alignItems: 'center', padding: '8px 0' },
    thinkingText: { color: t.textMuted, fontSize: 13, marginRight: 8 },
    dot:          { width: 7, height: 7, borderRadius: '50%', background: t.textMuted, display: 'inline-block', animation: 'bounce 1.2s infinite ease-in-out' },

    // Input bar
    inputWrap: { position: 'absolute', bottom: 0, left: 0, right: 0, padding: '0 16px 20px' },
    limitBar:  { textAlign: 'center', fontSize: 13, color: t.textMuted, padding: '8px 0 6px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 },
    upgradeBtn:{ background: 'none', border: 'none', color: t.accent, cursor: 'pointer', fontSize: 13, textDecoration: 'underline', padding: 0 },

    inputBox: {
      display: 'flex', alignItems: 'flex-end', gap: 8,
      background: t.bgInput, border: `1px solid ${t.inputBorder}`,
      borderRadius: 16, padding: '10px 12px',
      maxWidth: 760, margin: '0 auto',
      boxShadow: `0 4px 24px ${t.shadow}`,
    },
    plusBtn: { width: 32, height: 32, borderRadius: '50%', border: 'none', fontSize: 20, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, marginBottom: 2, lineHeight: 1, background: t.border, color: t.text },
    docBtn:  { width: 32, height: 32, borderRadius: '50%', border: 'none', fontSize: 16, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, marginBottom: 2, background: t.border, color: t.text },
    textarea: { flex: 1, background: 'transparent', border: 'none', outline: 'none', color: t.text, fontSize: 15, resize: 'none', lineHeight: 1.5, fontFamily: 'inherit', padding: '4px 0', minHeight: 24, maxHeight: 160, overflowY: 'auto' },
    inputRight: { display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0, marginBottom: 2 },
    roleTag:    { color: t.textFaint, fontSize: 12, whiteSpace: 'nowrap' },
    sendBtn:       { width: 32, height: 32, borderRadius: '50%', background: t.border, border: 'none', color: t.textMuted, fontSize: 16, cursor: 'not-allowed', display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'all 0.15s' },
    sendBtnActive: { background: '#c2410c', color: '#fff', cursor: 'pointer' },
  };
}

// ── Citation detail popup ─────────────────────────────────────────────────────
function CitationPopup({ citation, theme, onClose }) {
  const [article, setArticle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchArticle = async () => {
      try {
        const { default: axios } = await import('axios');
        const id = citation.id || citation.article_number || '';
        const res = await axios.get(`http://localhost:5000/api/chat/article/${encodeURIComponent(id)}`);
        setArticle(res.data);
      } catch {
        // Fallback: build from citation data directly
        setArticle({
          article_number: citation.article_number || citation.article || '',
          title:          citation.title || citation.law || '',
          description:    citation.description || citation.citation_text || '',
          law_name:       citation.law || citation.source_law || '',
          publication_year: citation.publication_year || '',
        });
      } finally {
        setLoading(false);
      }
    };
    fetchArticle();
  }, [citation]);

  // Close on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, [onClose]);

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 500 }}
      />
      {/* Modal */}
      <div style={{
        position: 'fixed', top: '50%', left: '50%',
        transform: 'translate(-50%, -50%)',
        background: theme.bgCard,
        border: `1px solid ${theme.border}`,
        borderRadius: 14,
        padding: '24px 28px',
        maxWidth: 560, width: '90%',
        maxHeight: '80vh', overflowY: 'auto',
        zIndex: 501,
        boxShadow: `0 20px 60px ${theme.shadow}`,
      }}>
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 20 }}>📖</span>
            <span style={{ color: theme.textMuted, fontSize: 12, fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.8 }}>
              Legal Reference
            </span>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: theme.textMuted, fontSize: 20, lineHeight: 1, padding: 0 }}
            aria-label="Close"
          >✕</button>
        </div>

        {loading && (
          <div style={{ color: theme.textMuted, fontSize: 14, padding: '20px 0', textAlign: 'center' }}>
            Loading article...
          </div>
        )}

        {!loading && article && (
          <>
            {/* Article number */}
            {article.article_number && (
              <div style={{ color: theme.accent, fontSize: 13, fontWeight: 700, marginBottom: 4 }}>
                Article {article.article_number}
              </div>
            )}

            {/* Title */}
            {article.title && (
              <h3 style={{ color: theme.text, fontSize: 17, fontWeight: 700, margin: '0 0 12px 0', lineHeight: 1.4 }}>
                {article.title}
              </h3>
            )}

            {/* Law name */}
            {article.law_name && (
              <div style={{ color: theme.textMuted, fontSize: 12, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 6 }}>
                <span>⚖️</span>
                <span>{article.law_name}{article.publication_year ? ` (${article.publication_year})` : ''}</span>
              </div>
            )}

            {/* Divider */}
            <div style={{ height: 1, background: theme.border, marginBottom: 16 }} />

            {/* Description */}
            <div style={{ color: theme.text, fontSize: 14, lineHeight: 1.8, whiteSpace: 'pre-wrap' }}>
              {article.description || article.simplified_answer || article.legal_answer || 'No content available.'}
            </div>

            {/* Legal answer (if different) */}
            {article.legal_answer && article.legal_answer !== article.description && (
              <>
                <div style={{ height: 1, background: theme.border, margin: '16px 0' }} />
                <div style={{ color: theme.textMuted, fontSize: 12, fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.8, marginBottom: 8 }}>
                  Legal Provision
                </div>
                <div style={{ color: theme.text, fontSize: 13, lineHeight: 1.7, fontStyle: 'italic', borderLeft: `3px solid ${theme.accent}`, paddingLeft: 12 }}>
                  {article.legal_answer}
                </div>
              </>
            )}

            {/* Disclaimer */}
            <div style={{ marginTop: 20, padding: '10px 14px', background: theme.bg, borderRadius: 8, border: `1px solid ${theme.border}`, color: theme.textMuted, fontSize: 12, lineHeight: 1.5 }}>
              ℹ️ This information is for general guidance only and does not constitute certified legal advice.
            </div>
          </>
        )}
      </div>
    </>
  );
}
