import { useState, useEffect } from 'react';
import { getMetrics, listUsers, updateUser, deleteUser, listConversations, getAuditLogs } from '../services/api';
import { getUserRole } from '../services/auth';
import { useNavigate } from 'react-router-dom';
import { useIsMobile } from '../hooks/useMediaQuery';

export default function Admin() {
  const [tab, setTab]               = useState('metrics');
  const [metrics, setMetrics]       = useState(null);
  const [users, setUsers]           = useState([]);
  const [conversations, setConversations] = useState([]);
  const [auditLogs, setAuditLogs]   = useState([]);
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
        {['metrics', 'users', 'conversations', 'audit'].map(t => (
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
};
