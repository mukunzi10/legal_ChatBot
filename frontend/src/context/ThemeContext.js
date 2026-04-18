import { createContext, useContext, useState, useEffect } from 'react';

const ThemeContext = createContext();

export const THEMES = {
  light: {
    name: 'Light',
    bg:         '#f5f5f0',
    bgSecondary:'#ebebeb',
    bgCard:     '#ffffff',
    bgInput:    '#ffffff',
    sidebar:    '#f0f0ec',
    topbar:     '#f0f0ec',
    border:     '#d8d8d0',
    text:       '#1a1a1a',
    textMuted:  '#666666',
    textFaint:  '#999999',
    userBubble: '#1a237e',
    userText:   '#ffffff',
    botBubble:  '#ffffff',
    botText:    '#1a1a1a',
    accent:     '#3949ab',
    accentText: '#ffffff',
    sendActive: '#c2410c',
    inputBorder:'#d0d0d0',
    shadow:     'rgba(0,0,0,0.08)',
  },
  dark: {
    name: 'Dark',
    bg:         '#212121',
    bgSecondary:'#2f2f2f',
    bgCard:     '#2f2f2f',
    bgInput:    '#2f2f2f',
    sidebar:    '#1a1a2e',
    topbar:     '#1a1a2e',
    border:     '#3a3a5e',
    text:       '#ececec',
    textMuted:  '#9fa8da',
    textFaint:  '#7986cb',
    userBubble: '#3949ab',
    userText:   '#ffffff',
    botBubble:  '#2f2f2f',
    botText:    '#ececec',
    accent:     '#3949ab',
    accentText: '#ffffff',
    sendActive: '#c2410c',
    inputBorder:'#3a3a5e',
    shadow:     'rgba(0,0,0,0.4)',
  },
};

// Auto = follow system preference
function getSystemTheme() {
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export function ThemeProvider({ children }) {
  const [mode, setMode] = useState(() => localStorage.getItem('colorMode') || 'auto');
  const [, forceUpdate] = useState(0);

  const resolvedTheme = mode === 'auto' ? getSystemTheme() : mode;
  const theme = THEMES[resolvedTheme] || THEMES.dark;

  useEffect(() => {
    if (mode !== 'auto') return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const handler = () => forceUpdate(n => n + 1);
    mq.addEventListener('change', handler);
    return () => mq.removeEventListener('change', handler);
  }, [mode]);

  const setColorMode = (m) => {
    setMode(m);
    localStorage.setItem('colorMode', m);
  };

  // Keep body background in sync so no flash of wrong color
  useEffect(() => {
    document.body.style.background = theme.bg;
    document.body.style.color = theme.text;
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ mode, setColorMode, theme, resolvedTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => useContext(ThemeContext);
