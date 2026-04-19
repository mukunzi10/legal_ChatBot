import React from 'react';

function CaseCard({ caseData }) {
  if (!caseData) return null;

  const { case_name, court, year, holding } = caseData;

  return (
    <div
      style={{
        padding: '12px 16px',
        marginBottom: '10px',
        borderLeft: '3px solid #3498db',
        backgroundColor: '#f8f9fa',
        borderRadius: '4px'
      }}
    >
      <div style={{ fontWeight: '600', color: '#2c3e50', marginBottom: '6px' }}>
        {case_name}
      </div>
      <div style={{ fontSize: '0.9rem', color: '#7f8c8d', marginBottom: '8px' }}>
        {court} • {year}
      </div>
      <div style={{ fontSize: '0.95rem', color: '#34495e', lineHeight: '1.5' }}>
        {holding}
      </div>
    </div>
  );
}

export default CaseCard;
