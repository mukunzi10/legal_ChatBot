/**
 * Typing suggestions dropdown — appears above the input bar
 * when the user has typed at least 2 characters.
 * Filters questions that match the current input.
 */

const ALL_QUESTIONS = {
  citizen: [
    // GBV & Family
    'What are my rights if I am a victim of domestic violence?',
    'Can my spouse force me into sex? Is that a crime?',
    'What is the legal age for marriage in Rwanda?',
    'Is polygamy allowed in Rwanda?',
    'What happens to children when parents divorce?',
    'How do I report domestic violence in Rwanda?',
    // Criminal
    'What is the punishment for murder in Rwanda?',
    'What is the penalty for theft in Rwanda?',
    'Is bribery a crime in Rwanda?',
    'What happens if someone threatens me physically?',
    // Land
    'Can women inherit land in Rwanda?',
    'Can the government take my land?',
    'How do I resolve a land dispute?',
    // Civil
    'What makes a contract valid in Rwanda?',
    'Can I sue someone who damaged my property?',
    // Constitutional
    'What are my rights if I am arrested?',
    'Is education free in Rwanda?',
    'Does the Constitution protect freedom of speech?',
  ],
  law_student: [
    // GBV & Family
    'How does Law 59/2008 define gender-based violence?',
    'What is the legal definition of conjugal rape under Rwandan law?',
    'What does Article 16 of Law 59/2008 prescribe for rape?',
    // Criminal
    'What is the penalty for premeditated murder under the Penal Code?',
    'How does the Penal Code define criminal attempt?',
    'What are the elements of the offense of fraud under Article 183?',
    'What is the penalty for drug trafficking under Article 282?',
    // Civil
    'What are the conditions for a valid contract under Law 45/2011?',
    'How does Law 45/2011 address breach of contract?',
    'What is the prescription period for civil claims in Rwanda?',
    // Land
    'What are the land tenure rights under Law 43/2013?',
    'How does Law 43/2013 regulate expropriation?',
    'What are the inheritance rights of women under Land Law 43/2013?',
    // Commercial
    'What are the fiduciary duties of directors under Law 17/2018?',
    'How does Law 17/2018 address company insolvency?',
    // Constitutional
    'What rights does Article 29 of the Constitution guarantee?',
    'How does the Constitution guarantee gender equality?',
  ],
  professional_lawyer: [
    // GBV & Family
    'Cite the full statutory provision for rape under Law 59/2008 Article 16.',
    'What is the complete penalty framework for GBV offenses under Law 59/2008?',
    // Criminal
    'Provide the full statutory text for intentional homicide under Penal Code Article 104.',
    'What are the aggravating circumstances for theft under Penal Code Article 172?',
    'What is the statutory penalty for corruption under Penal Code Article 624?',
    'What is the full penalty framework for drug trafficking under Article 282?',
    // Civil
    'What are the statutory grounds for contract rescission under Law 45/2011 Article 18?',
    'What is the prescription period for personal injury claims under Civil Code Article 2262?',
    // Land
    'What are the statutory requirements for land transfer under Law 43/2013 Article 35?',
    'What is the legal framework for expropriation compensation under Article 75?',
    // Commercial
    'What are the statutory duties of directors under Law 17/2018 Article 55?',
    'What is the liability framework for insolvent trading under Article 180?',
    // Constitutional
    'What procedural rights does Article 29 of the Constitution guarantee to accused persons?',
    'What is the constitutional basis for gender equality in decision-making positions?',
  ],
};

export default function SuggestedQuestions({ sessionRole, query, onSelect }) {
  if (!query || query.trim().length < 2) return null;

  const pool = ALL_QUESTIONS[sessionRole] || ALL_QUESTIONS.citizen;
  const q = query.toLowerCase();
  const matches = pool.filter(s => s.toLowerCase().includes(q)).slice(0, 5);

  if (matches.length === 0) return null;

  return (
    <div style={s.dropdown} role="listbox" aria-label="Suggestions">
      {matches.map((suggestion, i) => (
        <button
          key={i}
          style={s.item}
          role="option"
          onMouseDown={e => { e.preventDefault(); onSelect(suggestion); }}
          onMouseEnter={e => e.currentTarget.style.background = '#3a3a5e'}
          onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
          aria-label={suggestion}
        >
          <span style={s.icon}>🔍</span>
          <span style={s.text}>{highlight(suggestion, q)}</span>
        </button>
      ))}
    </div>
  );
}

/** Bold the matching part of the suggestion */
function highlight(text, query) {
  const idx = text.toLowerCase().indexOf(query);
  if (idx === -1) return text;
  return (
    <>
      {text.slice(0, idx)}
      <strong style={{ color: '#e8eaf6' }}>{text.slice(idx, idx + query.length)}</strong>
      {text.slice(idx + query.length)}
    </>
  );
}

const s = {
  dropdown: {
    position: 'absolute', bottom: '100%', left: 0, right: 0,
    background: '#2a2a3e', border: '1px solid #3a3a5e',
    borderRadius: '12px 12px 0 0', overflow: 'hidden',
    boxShadow: '0 -4px 20px rgba(0,0,0,0.4)',
    zIndex: 50, marginBottom: -1,
  },
  item: {
    display: 'flex', alignItems: 'center', gap: 10,
    width: '100%', padding: '10px 16px',
    background: 'transparent', border: 'none',
    borderBottom: '1px solid #3a3a5e',
    color: '#c5cae9', fontSize: 13, cursor: 'pointer',
    textAlign: 'left', transition: 'background 0.1s',
  },
  icon: { fontSize: 13, color: '#7986cb', flexShrink: 0 },
  text: { lineHeight: 1.4 },
};
