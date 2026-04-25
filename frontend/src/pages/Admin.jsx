import { useState, useEffect } from 'react';
import { getMetrics, listUsers, updateUser, deleteUser, listConversations, getAuditLogs } from '../services/api';
import { getUserRole } from '../services/auth';
import { useNavigate } from 'react-router-dom';
import { useIsMobile } from '../hooks/useMediaQuery';
import axios from 'axios';

const adminAPI = axios.create({ baseURL: 'http://localhost:5000/api' });
adminAPI.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token');
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});
const getDomainMetrics = (days = 30) => adminAPI.get(`/admin/metrics/domains?days=${days}`);
const listEscalations = (page = 1) => adminAPI.get(`/admin/escalations?page=${page}`);
const runEvaluation = () => adminAPI.get('/admin/evaluate/baseline');
const setRetrievalMode = (mode) => adminAPI.put('/admin/config/retrieval-mode', { mode });
const exportReport = (format, period) => adminAPI.get(`/admin/reports/export?format=${format}&period=${period}`, { responseType: format === 'pdf' ? 'blob' : 'text' });
const getOutdatedDocs = () => adminAPI.get('/admin/knowledge-base/outdated?days=90');
const getModelStatus = () => adminAPI.get('/admin/model/status');
const getKBEntries = (domain) => adminAPI.get(`/admin/knowledge-base/entries${domain ? '?domain=' + domain : ''}`);

export default function Admin() {
  const [tab, setTab]               = useState('metrics');
  const [metrics, setMetrics]       = useState(null);
  const [users, setUsers]           = useState([]);
  const [conversations, setConversations] = useState([]);
  const [auditLogs, setAuditLogs]   = useState([]);
  const [domainMetrics, setDomainMetrics] = useState(null);
  const [escalations, setEscalations] = useState([]);
  const [evalReport, setEvalReport] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [outdatedDocs, setOutdatedDocs] = useState(null);
  const [modelStatus, setModelStatus] = useState(null);
  const [kbEntries, setKbEntries]   = useState(null);
  const [loading, setLoading]       = useState(false);
  const isMobile = useIsMobile();
  const navigate = useNavigate();

  useEffect(() => {
    if (getUserRole() !== 'admin') { navigate('/chat'); return; }
    loadTab('metrics');
  }, []);

  const loadTab = async (t) => {
    setTab(t); setLoading(true);
    try {
      if (t === 'metrics')       { const r = await getMetrics();        setMetrics(r.data); }
      if (t === 'users')         { const r = await listUsers();         setUsers(r.data); }
      if (t === 'conversations') { const r = await listConversations(); setConversations(r.data.sessions); }
      if (t === 'audit')         { const r = await getAuditLogs();      setAuditLogs(r.data.logs); }
      if (t === 'domains')       { const r = await getDomainMetrics(30); setDomainMetrics(r.data); }
      if (t === 'escalations')   { const r = await listEscalations();   setEscalations(r.data.escalations); }
      if (t === 'outdated')      { const r = await getOutdatedDocs();   setOutdatedDocs(r.data); }
      if (t === 'model')         { const r = await getModelStatus();    setModelStatus(r.data); }
      if (t === 'knowledge')     { const r = await getKBEntries();      setKbEntries(r.data); }
    } catch { /* silent */ }
    setLoading(false);
  };

  const toggleUser  = async (u) => { await updateUser(u.user_id, { is_active: !u.is_active }); loadTab('users'); };
  const changeRole  = async (u, role) => { await updateUser(u.user_id, { role }); loadTab('users'); };
  const handleDelete = async (id) => {
    if (!window.confirm('Delete this user?')) return;
    await deleteUser(id); loadTab('users');
  };

  return (
    <div style={s.page}>
      <h2 style={s.title}>Admin Dashboard</h2>

      {/* Tabs */}
      <div style={s.tabs} role="tablist">
        {['metrics', 'domains', 'users', 'conversations', 'escalations', 'audit', 'evaluate', 'model', 'knowledge', 'outdated'].map(t => (
          <button key={t} role="tab" aria-selected={tab === t}
            style={{ ...s.tab, ...(tab === t ? s.activeTab : {}) }}
            onClick={() => loadTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      {loading && <p style={s.loading}>Loading...</p>}

      {/* Metrics */}
      {!loading && tab === 'metrics' && metrics && (
        <div style={s.grid}>
          {[
            { label: 'Active Users',   value: metrics.active_users },
            { label: 'Queries Today',  value: metrics.daily_queries },
            { label: 'Total Sessions', value: metrics.total_sessions },
            { label: '👍 Helpful',     value: metrics.rating_distribution?.['1']  || 0 },
            { label: '👎 Not Helpful', value: metrics.rating_distribution?.['-1'] || 0 },
          ].map(m => (
            <div key={m.label} style={s.metricCard}>
              <div style={s.metricValue}>{m.value}</div>
              <div style={s.metricLabel}>{m.label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Users */}
      {!loading && tab === 'users' && (
        isMobile
          ? <div style={s.cardList}>
              {users.map(u => (
                <div key={u.user_id} style={s.userCard}>
                  <div style={s.userCardName}>{u.full_name}</div>
                  <div style={s.userCardEmail}>{u.email}</div>
                  <div style={s.userCardRow}>
                    <select value={u.role} onChange={e => changeRole(u, e.target.value)} style={s.select}>
                      {['admin', 'legal_reviewer', 'registered_user'].map(r => <option key={r} value={r}>{r}</option>)}
                    </select>
                    <span>{u.is_active ? '✅' : '❌'}</span>
                  </div>
                  <div style={s.userCardActions}>
                    <button style={s.actionBtn} onClick={() => toggleUser(u)}>{u.is_active ? 'Deactivate' : 'Activate'}</button>
                    <button style={{ ...s.actionBtn, color: '#ef9a9a' }} onClick={() => handleDelete(u.user_id)}>Delete</button>
                  </div>
                </div>
              ))}
            </div>
          : <div style={s.tableWrap}>
              <table style={s.table}>
                <thead><tr>{['Name','Email','Role','Active','Actions'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
                <tbody>
                  {users.map(u => (
                    <tr key={u.user_id}>
                      <td style={s.td}>{u.full_name}</td>
                      <td style={s.td}>{u.email}</td>
                      <td style={s.td}>
                        <select value={u.role} onChange={e => changeRole(u, e.target.value)} style={s.select}>
                          {['admin', 'legal_reviewer', 'registered_user'].map(r => <option key={r} value={r}>{r}</option>)}
                        </select>
                      </td>
                      <td style={s.td}>{u.is_active ? '✅' : '❌'}</td>
                      <td style={s.td}>
                        <button style={s.actionBtn} onClick={() => toggleUser(u)}>{u.is_active ? 'Deactivate' : 'Activate'}</button>
                        <button style={{ ...s.actionBtn, color: '#ef9a9a' }} onClick={() => handleDelete(u.user_id)}>Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
      )}

      {/* Conversations */}
      {!loading && tab === 'conversations' && (
        <div style={s.tableWrap}>
          <table style={s.table}>
            <thead><tr>{['ID','User','Queries','Guest','Started'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
            <tbody>
              {conversations.map(c => (
                <tr key={c.session_id}>
                  <td style={s.td}>{c.session_id}</td>
                  <td style={s.td}>{c.user_id || '—'}</td>
                  <td style={s.td}>{c.query_count}</td>
                  <td style={s.td}>{c.is_guest ? 'Yes' : 'No'}</td>
                  <td style={s.td}>{new Date(c.started_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Audit */}
      {!loading && tab === 'audit' && (
        <div style={s.tableWrap}>
          <table style={s.table}>
            <thead><tr>{['Actor','Action','Entity','IP','Time'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
            <tbody>
              {auditLogs.map(l => (
                <tr key={l.log_id}>
                  <td style={s.td}>{l.actor_id || '—'}</td>
                  <td style={s.td}>{l.action}</td>
                  <td style={s.td}>{l.entity_type} #{l.entity_id}</td>
                  <td style={s.td}>{l.ip_address}</td>
                  <td style={s.td}>{new Date(l.timestamp).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Domains */}
      {!loading && tab === 'domains' && domainMetrics && (
        <div>
          <div style={s.domainInfo}>
            <span>Retrieval mode: <strong style={{ color: '#9fa8da' }}>{domainMetrics.retrieval_mode}</strong></span>
            <span style={{ marginLeft: 16 }}>Dataset entries: <strong style={{ color: '#9fa8da' }}>{domainMetrics.total_dataset_entries}</strong></span>
            <span style={{ marginLeft: 16 }}>
              Switch mode:{' '}
              {['semantic', 'tfidf', 'hybrid'].map(m => (
                <button key={m} style={{ ...s.modeBtn, ...(domainMetrics.retrieval_mode === m ? s.modeBtnActive : {}) }}
                  onClick={async () => {
                    try { await setRetrievalMode(m); const r = await getDomainMetrics(30); setDomainMetrics(r.data); } catch {}
                  }}>{m}</button>
              ))}
            </span>
          </div>
          <div style={s.tableWrap}>
            <table style={s.table}>
              <thead><tr>{['Domain','Queries','Helpful','Not Helpful','No-Match %','Alert'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
              <tbody>
                {(domainMetrics.domains || []).map(d => (
                  <tr key={d.domain}>
                    <td style={s.td}>{d.domain || '—'}</td>
                    <td style={s.td}>{d.total_queries}</td>
                    <td style={s.td}>{d.helpful}</td>
                    <td style={s.td}>{d.not_helpful}</td>
                    <td style={s.td}>{d.no_match_rate_pct}%</td>
                    <td style={s.td}>{d.alert ? <span style={{ color: '#ef9a9a' }}>⚠️ High no-match</span> : '✅'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Escalations */}
      {!loading && tab === 'escalations' && (
        <div style={s.tableWrap}>
          <table style={s.table}>
            <thead><tr>{['ID','Session','Domain','Topic','Status','Created'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
            <tbody>
              {escalations.map(e => (
                <tr key={e.request_id}>
                  <td style={s.td}>{e.request_id}</td>
                  <td style={s.td}>{e.session_id}</td>
                  <td style={s.td}>{e.legal_domain || '—'}</td>
                  <td style={s.td}>{e.legal_topic}</td>
                  <td style={s.td}>
                    <span style={{ color: e.status === 'pending' ? '#ffcc80' : e.status === 'referred' ? '#a5d6a7' : '#9fa8da' }}>
                      {e.status}
                    </span>
                  </td>
                  <td style={s.td}>{new Date(e.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Evaluate */}
      {tab === 'evaluate' && (
        <div>
          <div style={{ marginBottom: 16 }}>
            <button style={s.evalBtn} disabled={evalLoading}
              onClick={async () => {
                setEvalLoading(true);
                try { const r = await runEvaluation(); setEvalReport(r.data); } catch (e) { setEvalReport({ error: e.message }); }
                setEvalLoading(false);
              }}>
              {evalLoading ? 'Running evaluation...' : '▶ Run Baseline Evaluation'}
            </button>
            <span style={{ color: '#7986cb', fontSize: 12, marginLeft: 12 }}>
              Compares TF-IDF baseline vs current retrieval mode on 50 labelled queries
            </span>
          </div>
          {evalReport && !evalReport.error && (
            <div>
              <div style={s.evalGrid}>
                {['tfidf_baseline', Object.keys(evalReport).find(k => k.startsWith('enhanced_'))].filter(Boolean).map(key => {
                  const m = evalReport[key];
                  if (!m || typeof m !== 'object') return null;
                  return (
                    <div key={key} style={s.evalCard}>
                      <div style={s.evalCardTitle}>{key === 'tfidf_baseline' ? '📊 TF-IDF Baseline' : `🚀 Enhanced (${m.mode})`}</div>
                      {[['MRR', m.mrr], ['Recall@5', m.recall_at_5], ['Avg Latency', `${m.avg_latency_ms}ms`], ['No-Match Rate', `${m.no_match_rate_pct}%`]].map(([label, val]) => (
                        <div key={label} style={s.evalRow}>
                          <span style={s.evalLabel}>{label}</span>
                          <span style={s.evalVal}>{val}</span>
                        </div>
                      ))}
                    </div>
                  );
                })}
              </div>
              {evalReport.delta && (
                <div style={s.evalDelta}>
                  <strong style={{ color: '#9fa8da' }}>Improvement Delta:</strong>
                  {' '}MRR {evalReport.delta.mrr >= 0 ? '+' : ''}{evalReport.delta.mrr}
                  {' '}· Recall@5 {evalReport.delta.recall_at_5 >= 0 ? '+' : ''}{evalReport.delta.recall_at_5}
                  {' '}· {evalReport.improved ? <span style={{ color: '#a5d6a7' }}>✅ Enhanced mode outperforms baseline</span> : <span style={{ color: '#ef9a9a' }}>⚠️ No improvement detected</span>}
                </div>
              )}
              {evalReport.recommendation && (
                <div style={s.evalRec}>{evalReport.recommendation}</div>
              )}
            </div>
          )}
          {evalReport?.error && <div style={{ color: '#ef9a9a', marginTop: 12 }}>Error: {evalReport.error}</div>}
        </div>
      )}

      {/* Model Status — FR4 */}
      {!loading && tab === 'model' && modelStatus && (
        <div>
          <div style={s.grid}>
            {[
              { label: 'Model', value: modelStatus.model_name?.split('(')[0] || 'N/A' },
              { label: 'Fine-Tuned', value: modelStatus.fine_tuning?.applied ? 'Yes' : 'No' },
              { label: 'Articles', value: modelStatus.total_articles },
              { label: 'Active Mode', value: modelStatus.active_mode },
              { label: 'Top-1 Accuracy', value: modelStatus.performance?.top1_accuracy || 'N/A' },
              { label: 'Top-3 Accuracy', value: modelStatus.performance?.top3_accuracy || 'N/A' },
              { label: 'Precision', value: modelStatus.performance?.precision || 'N/A' },
              { label: 'Recall', value: modelStatus.performance?.recall || 'N/A' },
            ].map(m => (
              <div key={m.label} style={s.metricCard}>
                <div style={{ ...s.metricValue, fontSize: 18 }}>{m.value}</div>
                <div style={s.metricLabel}>{m.label}</div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 16, color: '#7986cb', fontSize: 12 }}>
            Training date: {modelStatus.fine_tuning?.training_date || 'N/A'} &nbsp;|&nbsp;
            Dataset: {modelStatus.training_dataset?.total_articles || 'N/A'} articles &nbsp;|&nbsp;
            Split: {modelStatus.training_dataset?.split_ratio || 'N/A'}
          </div>
        </div>
      )}

      {/* Outdated Documents — FR3.6 */}
      {!loading && tab === 'outdated' && outdatedDocs && (
        <div>
          <div style={s.grid}>
            {[
              { label: 'Total Checked', value: outdatedDocs.total_checked },
              { label: 'Outdated', value: outdatedDocs.outdated_count },
              { label: 'Current', value: outdatedDocs.current_count },
              { label: 'Missing Date', value: outdatedDocs.summary?.missing_date || 0 },
            ].map(m => (
              <div key={m.label} style={{ ...s.metricCard, borderColor: m.label === 'Outdated' && m.value > 0 ? '#ef9a9a' : '#3a3a5e' }}>
                <div style={{ ...s.metricValue, color: m.label === 'Outdated' && m.value > 0 ? '#ef9a9a' : '#9fa8da' }}>{m.value}</div>
                <div style={s.metricLabel}>{m.label}</div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 12, color: '#7986cb', fontSize: 12 }}>
            Threshold: {outdatedDocs.threshold_days} days | Cutoff: {outdatedDocs.cutoff_date}
          </div>
          {outdatedDocs.outdated_entries?.length > 0 && (
            <div style={{ ...s.tableWrap, marginTop: 12 }}>
              <table style={s.table}>
                <thead><tr>{['ID','Domain','Source Law','Article','Publication Date','Flag'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
                <tbody>
                  {outdatedDocs.outdated_entries.slice(0, 20).map((e, i) => (
                    <tr key={i}>
                      <td style={s.td}>{e.id}</td>
                      <td style={s.td}>{e.domain}</td>
                      <td style={s.td}>{e.source_law}</td>
                      <td style={s.td}>{e.article_reference}</td>
                      <td style={s.td}>{e.publication_date || '—'}</td>
                      <td style={s.td}><span style={{ color: '#ef9a9a' }}>{e.flag}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Knowledge Base — FR3.2 */}
      {!loading && tab === 'knowledge' && kbEntries && (
        <div>
          <div style={{ marginBottom: 12, color: '#9fa8da', fontSize: 13 }}>
            Total entries: <strong>{kbEntries.total}</strong> &nbsp;|&nbsp;
            Domains: {kbEntries.domains?.join(', ')}
            &nbsp;|&nbsp;
            <button style={s.evalBtn} onClick={async () => {
              const r = await exportReport('csv', 'monthly');
              const url = URL.createObjectURL(new Blob([r.data], { type: 'text/csv' }));
              const a = document.createElement('a'); a.href = url;
              a.download = 'lcs_report_monthly.csv'; a.click();
            }}>⬇ Export CSV</button>
            &nbsp;
            <button style={{ ...s.evalBtn, background: '#c62828' }} onClick={async () => {
              try {
                const r = await exportReport('pdf', 'monthly');
                const url = URL.createObjectURL(new Blob([r.data], { type: 'application/pdf' }));
                const a = document.createElement('a'); a.href = url;
                a.download = 'lcs_report_monthly.pdf'; a.click();
              } catch { alert('PDF export requires reportlab on server. Use CSV instead.'); }
            }}>⬇ Export PDF</button>
          </div>
          <div style={s.tableWrap}>
            <table style={s.table}>
              <thead><tr>{['ID','Domain','Source Law','Article','Intent','Publication Date'].map(h => <th key={h} style={s.th}>{h}</th>)}</tr></thead>
              <tbody>
                {kbEntries.entries?.slice(0, 30).map((e, i) => (
                  <tr key={i}>
                    <td style={s.td}>{e.id}</td>
                    <td style={s.td}>{e.domain}</td>
                    <td style={s.td}>{e.source_law}</td>
                    <td style={s.td}>{e.article_reference}</td>
                    <td style={s.td}>{e.intent}</td>
                    <td style={s.td}>{e.publication_date || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {kbEntries.total > 30 && <div style={{ color: '#7986cb', fontSize: 12, padding: 8 }}>Showing 30 of {kbEntries.total} entries</div>}
          </div>
        </div>
      )}
    </div>
  );
}

const s = {
  page:        { padding: '20px 12px', maxWidth: 1100, margin: '0 auto', flex: 1, color: '#ececec' },
  title:       { color: '#e8eaf6', marginBottom: 20, fontSize: 'clamp(18px, 3vw, 22px)' },
  tabs:        { display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' },
  tab:         { padding: '7px 14px', border: '1px solid #3a3a5e', borderRadius: 6, cursor: 'pointer', background: '#2f2f2f', fontSize: 13, color: '#9fa8da' },
  activeTab:   { background: '#3949ab', color: '#fff', border: '1px solid #3949ab' },
  loading:     { color: '#7986cb', fontStyle: 'italic' },
  grid:        { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: 12 },
  metricCard:  { background: '#2f2f2f', borderRadius: 10, padding: '18px 14px', textAlign: 'center', border: '1px solid #3a3a5e' },
  metricValue: { fontSize: 'clamp(24px, 5vw, 32px)', fontWeight: 700, color: '#9fa8da' },
  metricLabel: { fontSize: 12, color: '#7986cb', marginTop: 4 },
  tableWrap:   { overflowX: 'auto', borderRadius: 8 },
  table:       { width: '100%', borderCollapse: 'collapse', background: '#2f2f2f', minWidth: 480 },
  th:          { background: '#1a1a2e', padding: '10px 12px', textAlign: 'left', fontSize: 12, color: '#9fa8da', whiteSpace: 'nowrap' },
  td:          { padding: '10px 12px', borderBottom: '1px solid #3a3a5e', fontSize: 13, color: '#ececec' },
  select:      { padding: '4px 8px', background: '#1a1a2e', border: '1px solid #3a3a5e', borderRadius: 4, fontSize: 12, color: '#e8eaf6' },
  actionBtn:   { background: 'none', border: 'none', cursor: 'pointer', fontSize: 12, color: '#9fa8da', marginRight: 8 },
  // Mobile user cards
  cardList:    { display: 'flex', flexDirection: 'column', gap: 10 },
  userCard:    { background: '#2f2f2f', borderRadius: 10, padding: '14px 16px', border: '1px solid #3a3a5e', display: 'flex', flexDirection: 'column', gap: 8 },
  userCardName:  { color: '#e8eaf6', fontWeight: 600, fontSize: 14 },
  userCardEmail: { color: '#7986cb', fontSize: 12 },
  userCardRow:   { display: 'flex', alignItems: 'center', gap: 12 },
  userCardActions: { display: 'flex', gap: 10 },
  // Domain metrics
  domainInfo: { color: '#9fa8da', fontSize: 13, marginBottom: 12, padding: '8px 0', display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 8 },
  modeBtn:     { background: '#2f2f2f', border: '1px solid #3a3a5e', color: '#9fa8da', padding: '3px 10px', borderRadius: 4, cursor: 'pointer', fontSize: 12, marginLeft: 4 },
  modeBtnActive: { background: '#3949ab', color: '#fff', border: '1px solid #3949ab' },
  // Evaluate tab
  evalBtn:   { background: '#3949ab', color: '#fff', border: 'none', padding: '8px 18px', borderRadius: 6, cursor: 'pointer', fontSize: 13 },
  evalGrid:  { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 12, marginBottom: 16 },
  evalCard:  { background: '#2f2f2f', borderRadius: 10, padding: '14px 16px', border: '1px solid #3a3a5e' },
  evalCardTitle: { color: '#9fa8da', fontWeight: 600, fontSize: 13, marginBottom: 10 },
  evalRow:   { display: 'flex', justifyContent: 'space-between', marginBottom: 6 },
  evalLabel: { color: '#7986cb', fontSize: 12 },
  evalVal:   { color: '#e8eaf6', fontSize: 12, fontWeight: 600 },
  evalDelta: { background: '#1a1a2e', borderRadius: 8, padding: '10px 14px', fontSize: 13, color: '#c5cae9', marginBottom: 10 },
  evalRec:   { background: '#2b1f1f', borderRadius: 8, padding: '10px 14px', fontSize: 12, color: '#ef9a9a', border: '1px solid #7b2d2d' },
};