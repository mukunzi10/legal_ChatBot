/**
 * Renders a role-tailored response with basic markdown support:
 * **bold**, bullet points (•), and section headers.
 */
export default function RoleResponse({ text, role }) {
  if (!text) return null;

  const lines = text.split('\n');

  return (
    <div style={styles.wrap}>
      {lines.map((line, i) => {
        if (!line.trim()) return <div key={i} style={{ height: 6 }} />;

        // Section header: **Header**
        const headerMatch = line.match(/^\*\*(.+)\*\*$/);
        if (headerMatch) {
          return <div key={i} style={styles.header}>{headerMatch[1]}</div>;
        }

        // Inline bold within a line
        const rendered = renderInline(line);

        // Bullet point
        if (line.startsWith('•')) {
          return <div key={i} style={styles.bullet}>{renderInline(line.slice(1).trim())}</div>;
        }

        return <div key={i} style={styles.line}>{rendered}</div>;
      })}
    </div>
  );
}

function renderInline(text) {
  // Split on **bold** markers
  const parts = text.split(/\*\*(.+?)\*\*/g);
  return parts.map((part, i) =>
    i % 2 === 1
      ? <strong key={i} style={{ color: '#e8eaf6', fontWeight: 600 }}>{part}</strong>
      : part
  );
}

const styles = {
  wrap:   { fontSize: 14, lineHeight: 1.7, color: '#ececec' },
  header: { fontWeight: 700, color: '#9fa8da', fontSize: 13, textTransform: 'uppercase', letterSpacing: 0.8, marginTop: 10, marginBottom: 2 },
  line:   { marginBottom: 2 },
  bullet: { paddingLeft: 14, marginBottom: 2, position: 'relative' }
};
