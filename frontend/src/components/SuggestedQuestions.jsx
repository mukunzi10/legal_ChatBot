/**
 * Typing suggestions dropdown — appears above the input bar
 * when the user has typed at least 2 characters.
 * Filters questions that match the current input.
 */

const ALL_QUESTIONS = {
  citizen: [
    'What are my rights if I am a victim of domestic violence?',
    'Can my spouse force me into sex? Is that a crime?',
    'What should I do if someone threatens me physically?',
    'Can I report abuse even if the abuser is my family member?',
    'What is the legal age for marriage in Rwanda?',
    'Is polygamy allowed in Rwanda?',
    'What happens to children when parents divorce?',
    'Can I get a divorce if my spouse is abusive?',
    'What is the punishment for rape in Rwanda?',
    'What happens to someone who commits adultery?',
    'Is forced marriage a crime in Rwanda?',
    'What is the penalty for child abuse?',
    'What is gender-based violence?',
    'How do I report domestic violence in Rwanda?',
    'What is conjugal rape?',
  ],
  law_student: [
    'How does Law 59/2008 define gender-based violence?',
    'What is the legal definition of conjugal rape under Rwandan law?',
    'How is sexual slavery defined in Article 2 of Law 59/2008?',
    'What distinguishes adultery from concubinage under Rwandan law?',
    'What does Article 16 of Law 59/2008 prescribe for rape?',
    'What are the procedural requirements for prosecuting adultery?',
    'What penalties does Article 22 impose for polygamy?',
    'What rights does Law 59/2008 grant to GBV victims?',
    'What are the elements of the offense of forcible abduction?',
    'How does Rwandan law treat economic violence in marriage?',
    'What is the legal framework for divorce proceedings in Rwanda?',
    'How are child custody rights determined after divorce?',
    'What is the penalty for rape causing terminal illness?',
    'What is the definition of polygamy under Rwandan law?',
  ],
  professional_lawyer: [
    'Cite the full statutory provision for rape under Law 59/2008 Article 16.',
    'What is the complete penalty framework for GBV offenses under Law 59/2008?',
    'Provide the statutory definition and penalty for conjugal rape.',
    'What are the aggravating circumstances that elevate rape to life imprisonment?',
    'What procedural conditions govern prosecution of adultery under Articles 14–15?',
    'What is the evidentiary standard for GBV prosecutions in Rwanda?',
    'How does Law 59/2008 interact with the Rwandan Penal Code on sexual offenses?',
    'What are the statutory grounds for divorce under Rwandan family law?',
    'What civil remedies are available to GBV victims under Rwandan law?',
    'What are the statutory rights of children in custody disputes?',
    'How does Rwandan law address economic violence and property rights in marriage?',
    'What are the reporting obligations for GBV under Law 59/2008?',
    'What is the penalty for polygamy under Article 22?',
    'Define forcible abduction under Law 59/2008 Article 2.',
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
