import React from 'react';

const DOMAIN_ICONS = {
  gbv: '🛡️',
  family: '👨‍👩‍👧',
  criminal: '⚖️',
  civil: '📋',
  land: '🏠',
  commercial: '💼',
  constitutional: '📜'
};

const DOMAIN_LABELS = {
  gbv: 'GBV & Family Law',
  family: 'Family Law',
  criminal: 'Criminal Law',
  civil: 'Civil Law',
  land: 'Land Law',
  commercial: 'Commercial Law',
  constitutional: 'Constitutional Law'
};

const DOMAIN_COLORS = {
  gbv: '#e74c3c',
  family: '#3498db',
  criminal: '#9b59b6',
  civil: '#1abc9c',
  land: '#f39c12',
  commercial: '#34495e',
  constitutional: '#c0392b'
};

function DomainBadge({ domain }) {
  if (!domain) return null;

  const icon = DOMAIN_ICONS[domain] || '📚';
  const label = DOMAIN_LABELS[domain] || domain;
  const color = DOMAIN_COLORS[domain] || '#95a5a6';

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        padding: '4px 10px',
        borderRadius: '12px',
        backgroundColor: `${color}20`,
        color: color,
        fontSize: '0.85rem',
        fontWeight: '500',
        border: `1px solid ${color}40`
      }}
    >
      <span>{icon}</span>
      <span>{label}</span>
    </span>
  );
}

export default DomainBadge;
