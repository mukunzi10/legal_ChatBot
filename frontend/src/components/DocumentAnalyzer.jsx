/**
 * DocumentAnalyzer — legal document upload and analysis panel.
 * Available only for law_student and professional_lawyer roles.
 * Supports PDF and TXT files up to 5 MB.
 */
import { useState, useRef } from 'react';
import axios from 'axios';

const analyzeAPI = axios.create({ baseURL: 'http://localhost:5000/api' });
analyzeAPI.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token');
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

const DOC_TYPE_LABELS = {
  contract:     '📄 Contract',
  court_ruling: '🏛️ Court Ruling',
  statute:      '📜 Statute',
  petition:     '📝 Petition',
  unknown:      '❓ Unknown',
};

const DOMAIN_COLORS = {
  gbv: '#f48fb1', criminal: '#90caf9', civil: '#a5d6a7',
  land: '#fff176', commercial: '#ce93d8', constitutional: '#ffcc80',
};

export default function DocumentAnalyzer({ sessionRole, onClose }) {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  const handleFile = (f) => {
    setError(null);
    setResult(null);
    if (!f) return;
    const ext = f.name.split('.').pop().toLowerCase();
    if (!['pdf', 'txt'].includes(ext)) {
      setError('Only PDF and TXT files are supported.');
      return;
    }
    if (f.size > 5 * 1024 * 1024) {
      setError('File is too large. Maximum size is 5 MB.');
      return;
    }
    setFile(f);
  };

  const handleAnalyze = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('session_role', sessionRole);
      const res = await analyzeAPI.post('/analyze/document', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.error || 'Analysis failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={s.overlay} onClick={onClose}>
      <div style={s.panel} onClick={e => e.stopPropagation()}>
        {/* Header */}
        <div style={s.header}>
          <div>
            <div style={s.title}>📂 Document Analysis</div>
            <div style={s.subtitle}>Upload a legal document to identify its type and match it to Rwandan law</div>
          </div>
          <button style={s.closeBtn} onClick={onClose} aria-label="Close">✕</button>
        </div>

        {/* Upload area */}
        {!result && (
          <div
            style={{ ...s.dropZone, ...(dragging ? s.dropZoneActive : {}) }}
            onDragOver={e => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={e => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]); }}
            onClick={() => inputRef.current?.click()}
          >
            <input ref={inputRef} type="file" accept=".pdf,.txt" style={{ display: 'none' }}
              onChange={e => handleFile(e.target.files[0])} />
            <div style={s.dropIcon}>{file ? '📄' : '⬆️'}</div>
            <div style={s.dropText}>
              {file ? file.name : 'Drop a PDF or TXT file here, or click to browse'}
            </div>
            {file && <div style={s.fileSize}>{(file.size / 1024).toFixed(1)} KB</div>}
            <div style={s.dropHint}>Max 5 MB · PDF or TXT only</div>
          </div>
        )}

        {error && <div style={s.error}>{error}</div>}

        {/* Analyze button */}
        {file && !result && (
          <button style={s.analyzeBtn} onClick={handleAnalyze} disabled={loading}>
            {loading ? 'Analyzing...' : '🔍 Analyze Document'}
          </button>
        )}

        {/* Results */}
        {result && (
          <div style={s.results}>
            {/* Document type */}
            <div style={s.resultHeader}>
              <span style={s.docTypeBadge}>{DOC_TYPE_LABELS[result.document_type] || result.document_type}</span>
              <span style={s.confidence}>Confidence: {Math.round(result.confidence * 100)}%</span>
              <button style={s.resetBtn} onClick={() => { setResult(null); setFile(null); }}>Upload another</button>
            </div>

            {result.summary && (
              <div style={s.summary}>{result.summary}</div>
            )}

            {result.note && (
              <div style={s.kinyarwandaNote}>⚠️ {result.note}</div>
            )}

            {/* Matched provisions */}
            {result.matched_provisions?.length > 0 && (
              <div>
                <div style={s.sectionTitle}>Matched Rwandan Legal Provisions</div>
                {result.matched_provisions.map((mp, i) => (
                  <div key={i} style={s.matchBlock}>
                    <div style={s.clauseText}>"{mp.clause}"</div>
                    {mp.matches.map((m, j) => (
                      <div key={j} style={s.matchItem}>
                        <span style={{ ...s.domainDot, background: DOMAIN_COLORS[m.domain] || '#9fa8da' }} />
                        <div>
                          <div style={s.matchArticle}>{m.article}</div>
                          <div style={s.matchSummary}>{m.summary}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}

            {result.matched_provisions?.length === 0 && (
              <div style={s.noMatch}>No matching Rwandan legal provisions found for the extracted clauses.</div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

const s = {
  overlay: {
    position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)',
    display: 'flex', alignItems: 'flex-end', justifyContent: 'center',
    zIndex: 600, padding: 16, backdropFilter: 'blur(4px)',
  },
  panel: {
    background: '#1e1e2e', borderRadius: '14px 14px 0 0', width: '100%', maxWidth: 680,
    maxHeight: '80vh', display: 'flex', flexDirection: 'column',
    border: '1px solid #3a3a5e', boxShadow: '0 -8px 40px rgba(0,0,0,0.6)',
    overflow: 'hidden',
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
    padding: '16px 20px', borderBottom: '1px solid #3a3a5e', flexShrink: 0,
  },
  title:    { color: '#e8eaf6', fontWeight: 700, fontSize: 15 },
  subtitle: { color: '#7986cb', fontSize: 12, marginTop: 3 },
  closeBtn: { background: 'none', border: '1px solid #3a3a5e', color: '#9fa8da', width: 30, height: 30, borderRadius: 6, cursor: 'pointer', fontSize: 14, display: 'flex', alignItems: 'center', justifyContent: 'center' },
  dropZone: {
    margin: '16px 20px', border: '2px dashed #3a3a5e', borderRadius: 10,
    padding: '28px 20px', textAlign: 'center', cursor: 'pointer',
    transition: 'border-color 0.15s, background 0.15s',
  },
  dropZoneActive: { borderColor: '#3949ab', background: '#1a1a3e' },
  dropIcon: { fontSize: 32, marginBottom: 8 },
  dropText: { color: '#c5cae9', fontSize: 14, marginBottom: 4 },
  fileSize: { color: '#7986cb', fontSize: 12, marginBottom: 4 },
  dropHint: { color: '#4a4a6e', fontSize: 11 },
  error:    { margin: '0 20px 12px', color: '#ef9a9a', fontSize: 13, background: '#2b1f1f', padding: '8px 12px', borderRadius: 6 },
  analyzeBtn: {
    margin: '0 20px 16px', background: '#3949ab', color: '#fff',
    border: 'none', padding: '10px 0', borderRadius: 8, cursor: 'pointer',
    fontSize: 14, fontWeight: 600,
  },
  results: { flex: 1, overflowY: 'auto', padding: '0 20px 20px', scrollbarWidth: 'thin', scrollbarColor: '#3a3a5e transparent' },
  resultHeader: { display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12, flexWrap: 'wrap' },
  docTypeBadge: { background: '#3949ab', color: '#fff', padding: '3px 12px', borderRadius: 10, fontSize: 13, fontWeight: 600 },
  confidence: { color: '#7986cb', fontSize: 12 },
  resetBtn: { marginLeft: 'auto', background: 'none', border: '1px solid #3a3a5e', color: '#9fa8da', padding: '3px 10px', borderRadius: 6, cursor: 'pointer', fontSize: 12 },
  summary: { background: '#16213e', borderRadius: 8, padding: '10px 14px', color: '#c5cae9', fontSize: 13, lineHeight: 1.6, marginBottom: 14 },
  kinyarwandaNote: { background: '#2b2b1f', border: '1px solid #5c5c1e', borderRadius: 6, padding: '8px 12px', color: '#fff176', fontSize: 12, marginBottom: 12 },
  sectionTitle: { color: '#9fa8da', fontSize: 12, textTransform: 'uppercase', letterSpacing: 0.8, marginBottom: 10, fontWeight: 600 },
  matchBlock: { background: '#2f2f2f', borderRadius: 8, padding: '12px 14px', marginBottom: 10, border: '1px solid #3a3a5e' },
  clauseText: { color: '#7986cb', fontSize: 12, fontStyle: 'italic', marginBottom: 8, lineHeight: 1.5 },
  matchItem: { display: 'flex', alignItems: 'flex-start', gap: 8, marginBottom: 6 },
  domainDot: { width: 8, height: 8, borderRadius: '50%', flexShrink: 0, marginTop: 4 },
  matchArticle: { color: '#e8eaf6', fontSize: 13, fontWeight: 600, marginBottom: 2 },
  matchSummary: { color: '#9fa8da', fontSize: 12, lineHeight: 1.5 },
  noMatch: { color: '#7986cb', fontSize: 13, textAlign: 'center', padding: '20px 0' },
};
