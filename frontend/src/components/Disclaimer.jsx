export default function Disclaimer() {
  return (
    <div style={styles.box} role="note" aria-label="Legal disclaimer">
      <strong>⚠️ Legal Disclaimer:</strong> This information is for general educational purposes only
      and does not constitute legal advice. For certified legal opinion, please consult a qualified
      attorney or contact the <a href="https://rba.org.rw" target="_blank" rel="noreferrer">Rwanda Bar Association</a>.
    </div>
  );
}

const styles = {
  box: {
    background: '#fff8e1',
    border: '1px solid #f9a825',
    borderRadius: 6,
    padding: '10px 14px',
    fontSize: 13,
    color: '#555',
    marginTop: 8
  }
};
