import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { isAuthenticated, getUser, getUserRole, logout } from '../services/auth';
import { useIsMobile } from '../hooks/useMediaQuery';
import { useTheme } from '../context/ThemeContext';
import SavedPanel from './SavedPanel';

const NAV = [
  { icon: '＋', label: 'New Chat',  action: 'new'      },
  { icon: '🔍', label: 'Search',    action: 'search'   },
  { icon: '📚', label: 'Saved',     action: 'saved'    },
  { icon: '💬', label: 'History',   action: 'history'  },
  { icon: '⚙️', label: 'Settings',  action: 'settings' },
];

export default function Layout({ children }) {
  const [activePanel, setActivePanel] = useState(null);
  const [searchQuery, setSearchQuery]  = useState('');
  const { theme, resolvedTheme } = useTheme();
  const isMobile = useIsMobile();
  const navigate  = useNavigate();
  const location  = useLocation();
  const auth  = isAuthenticated();
  const user  = getUser();
  const role  = getUserRole();

  const isAuthPage = ['/login', '/register', '/forgot-password', '/select-role'].includes(location.pathname);
  if (isAuthPage) return <>{children}</>;

  const BG_SIDEBAR = theme.sidebar;
  const BG_PANEL   = resolvedTheme === 'light' ? '#ebebeb' : '#16213e';
  const BG_PANEL_BORDER = resolvedTheme === 'light' ? '#d0d0c8' : '#0f3460';

  const handleNav = (action) => {
    if (!auth && ['saved', 'history', 'settings'].includes(action)) {
      navigate('/login'); return;
    }
    if (action === 'new') {
      auth ? navigate('/select-role') : navigate('/chat');
      setActivePanel(null); return;
    }
    setActivePanel(prev => prev === action ? null : action);
  };

  const initials = user?.full_name
    ? user.full_name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
    : '?';

  return (
    <div style={{ ...s.shell, background: theme.bg }}>

      {/* ── Desktop: left icon sidebar ── */}
      {!isMobile && (
        <aside style={{ ...s.sidebar, background: BG_SIDEBAR, borderRight: `1px solid ${theme.border}` }} aria-label="Main sidebar">
          <div style={s.sideTop}>
            <div style={s.logo}>⚖️</div>
            {NAV.map(item => (
              <button key={item.action}
                style={{ ...s.iconBtn, ...(activePanel === item.action ? s.iconBtnActive : {}) }}
                title={item.label} onClick={() => handleNav(item.action)} aria-label={item.label}>
                <span style={{ ...s.iconGlyph, color: activePanel === item.action ? '#fff' : theme.textMuted }}>{item.icon}</span>
              </button>
            ))}
            {auth && role === 'admin' && (
              <button style={{ ...s.iconBtn, ...(location.pathname === '/admin' ? s.iconBtnActive : {}) }}
                title="Admin" onClick={() => { navigate('/admin'); setActivePanel(null); }} aria-label="Admin">
                <span style={{ ...s.iconGlyph, color: location.pathname === '/admin' ? '#fff' : theme.textMuted }}>🛡️</span>
              </button>
            )}
          </div>
          <div style={s.sideBottom}>
            {auth
              ? <UserMenu user={user} initials={initials} navigate={navigate} />
              : <button style={s.iconBtn} title="Login" onClick={() => navigate('/login')}>
                  <span style={s.iconGlyph}>🔑</span>
                </button>
            }
          </div>
        </aside>
      )}

      {/* ── Slide-out panel (desktop) ── */}
      {!isMobile && activePanel && (
        <aside style={{ ...s.panel, background: BG_PANEL, borderRight: `1px solid ${BG_PANEL_BORDER}` }} aria-label={`${activePanel} panel`}>
          <PanelContent panel={activePanel} searchQuery={searchQuery}
            setSearchQuery={setSearchQuery} navigate={navigate} setActivePanel={setActivePanel} />
        </aside>
      )}

      {/* ── Mobile: slide-down panel overlay ── */}
      {isMobile && activePanel && (
        <>
          <div style={s.mobileOverlay} onClick={() => setActivePanel(null)} />
          <aside style={{ ...s.mobilePanel, background: BG_PANEL, borderBottom: `1px solid ${BG_PANEL_BORDER}` }} aria-label={`${activePanel} panel`}>
            <button style={s.mobilePanelClose} onClick={() => setActivePanel(null)}>✕</button>
            <PanelContent panel={activePanel} searchQuery={searchQuery}
              setSearchQuery={setSearchQuery} navigate={navigate} setActivePanel={setActivePanel} />
          </aside>
        </>
      )}

      {/* ── Right column ── */}
      <div style={s.rightCol}>
        {/* Top bar */}
        <header style={{ ...s.topbar, background: BG_SIDEBAR, borderBottom: `1px solid ${theme.border}` }} aria-label="Top navigation">
          <span style={{ ...s.topBrand, color: theme.text }}>
            {isMobile ? '⚖️' : 'Rwanda Legal Chatbot'}
          </span>
          <div style={s.topRight}>
            {auth
              ? <span style={{ ...s.topUser, color: theme.textMuted }}>{isMobile ? initials : user?.full_name}</span>
              : <>
                  <button style={{ ...s.topBtn, border: `1px solid ${theme.border}`, color: theme.textMuted }} onClick={() => navigate('/login')}>Login</button>
                  <button style={s.topBtnPrimary} onClick={() => navigate('/register')}>Register</button>
                </>
            }
          </div>
        </header>

        {/* Main */}
        <main style={{ ...s.main, background: theme.bg }}>{children}</main>

        {/* ── Mobile: bottom nav bar ── */}
        {isMobile && (
          <nav style={{ ...s.bottomNav, background: BG_SIDEBAR, borderTop: `1px solid ${theme.border}` }} aria-label="Mobile navigation">
            {NAV.map(item => (
              <button key={item.action}
                style={{ ...s.bottomNavBtn, ...(activePanel === item.action ? s.bottomNavBtnActive : {}) }}
                onClick={() => handleNav(item.action)} aria-label={item.label}>
                <span style={s.bottomNavIcon}>{item.icon}</span>
                <span style={{ ...s.bottomNavLabel, color: theme.textFaint }}>{item.label}</span>
              </button>
            ))}
            {auth
              ? <button style={s.bottomNavBtn} onClick={() => handleNav('settings')} aria-label="Profile">
                  <span style={{ ...s.bottomNavIcon, fontSize: 13, background: '#3949ab', borderRadius: '50%', width: 24, height: 24, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontWeight: 700 }}>{initials}</span>
                  <span style={s.bottomNavLabel}>Me</span>
                </button>
              : <button style={s.bottomNavBtn} onClick={() => navigate('/login')} aria-label="Login">
                  <span style={s.bottomNavIcon}>🔑</span>
                  <span style={s.bottomNavLabel}>Login</span>
                </button>
            }
          </nav>
        )}
      </div>
    </div>
  );
}

// ── Panel content ─────────────────────────────────────────────────────────────
function PanelContent({ panel, searchQuery, setSearchQuery, navigate, setActivePanel }) {
  const { theme, resolvedTheme } = useTheme();
  const go = (path) => { navigate(path); setActivePanel(null); };
  const panelBg   = resolvedTheme === 'light' ? '#ebebeb'  : '#16213e';
  const panelText = resolvedTheme === 'light' ? '#1a1a1a'  : '#e8eaf6';
  const panelMuted= resolvedTheme === 'light' ? '#555555'  : '#c5cae9';
  const panelBorder=resolvedTheme === 'light' ? '#d0d0c8'  : '#0f3460';
  const inputBg   = resolvedTheme === 'light' ? '#ffffff'  : '#0f3460';
  const btnBg     = resolvedTheme === 'light' ? '#d8d8d0'  : '#0f3460';

  if (panel === 'search') return (
    <div style={p.inner}>
      <h3 style={{ ...p.title, color: panelText }}>Search</h3>
      <input style={{ ...p.searchInput, background: inputBg, color: panelText, border: `1px solid ${panelBorder}` }}
        placeholder="Search saved chats..." value={searchQuery}
        onChange={e => setSearchQuery(e.target.value)} autoFocus aria-label="Search" />
    </div>
  );
  if (panel === 'saved') return (
    <div style={p.inner}>
      <h3 style={{ ...p.title, color: panelText }}>📚 Saved References</h3>
      <SavedPanel searchQuery={searchQuery} navigate={navigate} />
    </div>
  );
  if (panel === 'history') return (
    <div style={p.inner}>
      <h3 style={{ ...p.title, color: panelText }}>💬 Chat History</h3>
      <SavedPanel searchQuery="" navigate={navigate} showAll />
    </div>
  );
  if (panel === 'settings') return (
    <div style={p.inner}>
      <h3 style={{ ...p.title, color: panelText }}>⚙️ Settings</h3>
      {[
        { label: 'Switch Role',       action: () => go('/select-role') },
        { label: 'Appearance',        action: () => go('/appearance')  },
        { label: 'View Saved Chats',  action: () => go('/saved')       },
        { label: 'Log out',           action: logout, danger: true     },
      ].map(item => (
        <div key={item.label} style={{ ...p.settingItem, borderBottom: `1px solid ${panelBorder}` }}>
          <span style={{ ...p.settingLabel, color: panelMuted }}>{item.label}</span>
          <button style={{ ...p.settingBtn, background: btnBg, color: item.danger ? '#ef9a9a' : panelMuted, borderColor: item.danger ? '#c62828' : panelBorder }}
            onClick={item.action}>
            {item.danger ? 'Logout' : 'Open'}
          </button>
        </div>
      ))}
    </div>
  );
  return null;
}

// ── UserMenu popup ────────────────────────────────────────────────────────────
function UserMenu({ user, initials, navigate }) {
  const [open, setOpen] = useState(false);
  const { theme, resolvedTheme } = useTheme();
  const popupBg     = resolvedTheme === 'light' ? '#ffffff' : '#2a2a3e';
  const popupBorder = resolvedTheme === 'light' ? '#d8d8d0' : '#3a3a5e';
  const itemColor   = resolvedTheme === 'light' ? '#1a1a1a' : '#e8eaf6';
  const emailColor  = resolvedTheme === 'light' ? '#666'    : '#9fa8da';
  useEffect(() => {
    if (!open) return;
    const close = () => setOpen(false);
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [open]);
  const go = (path) => { setOpen(false); navigate(path); };

  return (
    <div style={um.wrap} onMouseDown={e => e.stopPropagation()}>
      <button style={um.avatar} onClick={() => setOpen(o => !o)} aria-label="User menu" aria-expanded={open}>
        {initials}
      </button>
      {open && (
        <div style={{ ...um.popup, background: popupBg, border: `1px solid ${popupBorder}` }} role="menu">
          <div style={{ ...um.email, color: emailColor }}>{user?.email}</div>
          <div style={{ ...um.divider, background: popupBorder }} />
          <button style={{ ...um.item, color: itemColor }} onClick={() => go('/select-role')} role="menuitem"><span style={um.icon}>⚙️</span> Settings</button>
          <button style={{ ...um.item, color: itemColor }} onClick={() => go('/appearance')}  role="menuitem"><span style={um.icon}>🎨</span> Appearance</button>
          <button style={{ ...um.item, color: itemColor }} onClick={() => go('/chat')}        role="menuitem"><span style={um.icon}>❓</span> Get help</button>
          <div style={{ ...um.divider, background: popupBorder }} />
          <button style={{ ...um.item, color: '#ef9a9a' }} onClick={logout} role="menuitem"><span style={um.icon}>🚪</span> Log out</button>
        </div>
      )}
    </div>
  );
}

// ── Styles ────────────────────────────────────────────────────────────────────
const s = {
  shell:   { display: 'flex', height: '100vh', overflow: 'hidden' },
  // Desktop sidebar
  sidebar: { width: 52, minWidth: 52, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center', paddingTop: 8, paddingBottom: 12, zIndex: 100, boxShadow: '2px 0 8px rgba(0,0,0,0.3)' },
  sideTop:    { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4, width: '100%' },
  sideBottom: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 },
  logo:       { fontSize: 22, marginBottom: 12, width: 38, height: 38, display: 'flex', alignItems: 'center', justifyContent: 'center' },
  iconBtn:    { width: 38, height: 38, borderRadius: 8, border: 'none', background: 'transparent', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' },
  iconBtnActive: { background: '#3949ab' },
  iconGlyph:  { fontSize: 17, lineHeight: 1 },
  // Desktop panel
  panel: { width: 280, minWidth: 280, background: '#16213e', borderRight: '1px solid #0f3460', overflowY: 'auto', zIndex: 90 },
  // Mobile overlay + panel
  mobileOverlay: { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 200 },
  mobilePanel:   { position: 'fixed', top: 0, left: 0, right: 0, maxHeight: '75vh', background: '#16213e', borderBottom: '1px solid #0f3460', overflowY: 'auto', zIndex: 201, borderRadius: '0 0 16px 16px' },
  mobilePanelClose: { position: 'absolute', top: 12, right: 16, background: 'none', border: 'none', color: '#9fa8da', fontSize: 18, cursor: 'pointer' },
  // Right column
  rightCol: { flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', minWidth: 0 },
  topbar:   { height: 44, minHeight: 44, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 16px', boxShadow: '0 1px 4px rgba(0,0,0,0.3)', zIndex: 80, flexShrink: 0 },
  topBrand: { color: '#e8eaf6', fontWeight: 700, fontSize: 15 },
  topRight: { display: 'flex', alignItems: 'center', gap: 8 },
  topUser:  { color: '#9fa8da', fontSize: 13 },
  topBtn:        { background: 'transparent', border: '1px solid #5c6bc0', color: '#c5cae9', padding: '4px 10px', borderRadius: 4, cursor: 'pointer', fontSize: 12 },
  topBtnPrimary: { background: '#3949ab', border: 'none', color: '#fff', padding: '4px 10px', borderRadius: 4, cursor: 'pointer', fontSize: 12 },
  main: { flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', minHeight: 0 },
  // Mobile bottom nav
  bottomNav: { display: 'flex', flexShrink: 0 },
  bottomNavBtn:    { flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '8px 4px', background: 'none', border: 'none', cursor: 'pointer', gap: 2 },
  bottomNavBtnActive: { background: 'rgba(57,73,171,0.3)' },
  bottomNavIcon:   { fontSize: 18, lineHeight: 1 },
  bottomNavLabel:  { fontSize: 9, color: '#7986cb', letterSpacing: 0.3 },
};

const p = {
  inner:       { padding: '20px 16px', paddingTop: 48 },
  title:       { color: '#e8eaf6', fontSize: 14, fontWeight: 700, marginBottom: 16, marginTop: 0 },
  searchInput: { width: '100%', padding: '8px 10px', background: '#0f3460', border: '1px solid #3949ab', borderRadius: 6, color: '#e8eaf6', fontSize: 13, boxSizing: 'border-box', outline: 'none' },
  settingItem: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 0', borderBottom: '1px solid #0f3460' },
  settingLabel:{ color: '#c5cae9', fontSize: 13 },
  settingBtn:  { background: '#0f3460', border: '1px solid #3949ab', color: '#7986cb', padding: '4px 12px', borderRadius: 4, cursor: 'pointer', fontSize: 12 },
  dangerBtn:   { color: '#ef9a9a', borderColor: '#c62828' },
};

const um = {
  wrap:   { position: 'relative' },
  avatar: { width: 34, height: 34, borderRadius: '50%', background: '#3949ab', color: '#fff', border: 'none', cursor: 'pointer', fontSize: 13, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center' },
  popup:  { position: 'absolute', bottom: 44, left: 8, background: '#2a2a3e', border: '1px solid #3a3a5e', borderRadius: 10, padding: '6px 0', minWidth: 230, boxShadow: '0 8px 32px rgba(0,0,0,0.5)', zIndex: 200 },
  email:  { color: '#9fa8da', fontSize: 12, padding: '8px 16px 10px', fontWeight: 500 },
  divider:{ height: 1, background: '#3a3a5e', margin: '4px 0' },
  item:   { display: 'flex', alignItems: 'center', gap: 10, width: '100%', padding: '9px 16px', background: 'none', border: 'none', color: '#e8eaf6', fontSize: 14, cursor: 'pointer', textAlign: 'left' },
  icon:   { fontSize: 16, width: 20, textAlign: 'center' },
};
