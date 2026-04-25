/**
 * Renders a role-tailored response with basic markdown support:
 * **bold**, bullet points (•), and section headers.
 */
import { useTheme } from '../context/ThemeContext';

export default function RoleResponse({ text, role }) {
  const { theme } = useTheme();
  if (!text) return null;

  const lines = text.split('\n');

  return (
    <div style={{ fontSize: 14, lineHeight: 1.7, color: theme.botText }}>
      {lines.map((line, i) => {
        if (!line.trim()) return <div key={i} style={{ height: 6 }} />;

        // Section header: **Header**
        const headerMatch = line.match(/^\*\*(.+)\*\*$/);
        if (headerMatch) {
          return (
            <div key={i} style={{ fontWeight: 700, color: theme.accent, fontSize: 13, textTransform: 'uppercase', letterSpacing: 0.8, marginTop: 10, marginBottom: 2 }}>
              {headerMatch[1]}
            </div>
          );
        }

        // Bullet point
        if (line.startsWith('•')) {
          return (
            <div key={i} style={{ paddingLeft: 14, marginBottom: 2 }}>
              {renderInline(line.slice(1).trim(), theme)}
            </div>
          );
        }

        return <div key={i} style={{ marginBottom: 2 }}>{renderInline(line, theme)}</div>;
      })}
    </div>
  );
}

function renderInline(text, theme) {
  const parts = text.split(/\*\*(.+?)\*\*/g);
  return parts.map((part, i) =>
    i % 2 === 1
      ? <strong key={i} style={{ color: theme.text, fontWeight: 600 }}>{part}</strong>
      : part
  );
}
