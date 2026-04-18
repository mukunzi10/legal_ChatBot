import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { ThemeProvider } from './context/ThemeContext';

document.body.style.margin = '0';
document.body.style.padding = '0';
document.body.style.height = '100vh';
const rootEl = document.getElementById('root');
rootEl.style.height = '100vh';
// Apply saved theme immediately to prevent flash
const savedMode = localStorage.getItem('colorMode') || 'auto';
const isDark = savedMode === 'dark' || (savedMode === 'auto' && window.matchMedia('(prefers-color-scheme: dark)').matches);
document.body.style.background = isDark ? '#212121' : '#f5f5f0';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <ThemeProvider>
      <App />
    </ThemeProvider>
  </React.StrictMode>
);
