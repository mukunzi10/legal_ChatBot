# Rwanda Legal AI - Quick Start Guide

## ✅ System is Ready!

The backend is running successfully with:
- ✅ 99 legal entries loaded across 6 domains
- ✅ 8 judicial decisions loaded
- ✅ Semantic search embeddings cached
- ✅ All services initialized

## Current Status

**Backend**: Running on http://localhost:5000
**Frontend**: Ready to start on http://localhost:3000

## Start the Frontend

Open a new terminal and run:

```bash
cd frontend
npm start
```

The app will open at http://localhost:3000

## Test the System

### 1. As a Guest (No Login Required)
- Go to http://localhost:3000
- Select your role: Citizen, Law Student, or Legal Professional
- Ask questions like:
  - "What is the punishment for murder in Rwanda?"
  - "Can women inherit land in Rwanda?"
  - "What makes a contract valid?"
- You get 3 free queries as a guest

### 2. As a Registered User
- Click "Register" and create an account
- Login with your credentials
- Unlimited queries
- Save chat sessions
- Access document analysis (students/lawyers only)

### 3. As a Law Student or Lawyer
After login, you'll see:
- **Judicial cases** linked to legal provisions
- **Document analysis button** (📂) in the chat input
- Upload PDF or TXT legal documents
- Get document classification and clause matching

### 4. As an Admin
Login with admin credentials, then:
- Go to Admin Dashboard
- View metrics by legal domain
- Manage users
- View escalation requests
- Switch retrieval mode (semantic/tfidf/hybrid)
- Run baseline evaluation

## Key Features to Test

### Semantic Search
Ask the same question in different ways:
- "What happens if I kill someone?"
- "Murder penalty in Rwanda"
- "Punishment for taking a life"

All should return relevant results about murder laws.

### Domain Coverage
Try questions from different domains:
- **Criminal**: "What is the penalty for theft?"
- **Civil**: "Can I sue for damages?"
- **Land**: "Who can own land in Rwanda?"
- **Commercial**: "How do I register a company?"
- **Constitutional**: "What are my rights if arrested?"
- **GBV/Family**: "What is the legal age for marriage?"

### Role-Tailored Responses
Ask the same question with different roles:
- **Citizen**: Gets plain-language explanation
- **Law Student**: Gets legal provision + references + related cases
- **Lawyer**: Gets full statutory text + citations + cross-references

### Document Analysis (Students/Lawyers Only)
1. Login as law student or lawyer
2. Click the 📂 button in chat input
3. Upload a legal document (PDF or TXT)
4. Get:
   - Document type classification
   - Extracted legal clauses
   - Matching Rwandan law provisions

### Citations
Every response includes:
- Source law name and number
- Article reference
- Publication year
- Format: "Law Name No. X/YYYY, Article N (YYYY)"

### Judicial Cases (Students/Lawyers Only)
Responses include up to 3 related court cases with:
- Case name
- Court
- Year
- One-sentence holding

## Admin Features

### Domain Metrics
- Query volume by domain
- Rating breakdown (helpful/not helpful)
- No-match rate per domain
- Alert when no-match rate > 20%

### Retrieval Mode Switching
Switch between:
- **Semantic**: Meaning-based search (default)
- **TF-IDF**: Keyword-based search (baseline)
- **Hybrid**: Combined approach (0.6 semantic + 0.4 TF-IDF)

### Baseline Evaluation
Run comparison between TF-IDF and semantic search:
- Mean Reciprocal Rank (MRR)
- Recall@5
- Average latency
- No-match rate
- Improvement delta

## Sample Questions by Domain

### Criminal Law
- What is the punishment for murder in Rwanda?
- What happens if you steal in Rwanda?
- Is defamation a crime in Rwanda?
- What is the penalty for assault?

### Civil Law
- What makes a contract valid in Rwanda?
- Can I sue someone who damaged my property?
- Is a verbal agreement legally binding?
- What happens if someone breaks a contract?

### Land Law
- Can women inherit land in Rwanda?
- Who can own land in Rwanda?
- Can the government take my land?
- How do I resolve a land dispute?

### Commercial Law
- How do I register a company in Rwanda?
- What are the duties of a company director?
- What rights do shareholders have?

### Constitutional Law
- What are my rights if I am arrested?
- Is freedom of speech protected in Rwanda?
- Are men and women equal under Rwandan law?

### GBV & Family Law
- What is the legal age for marriage in Rwanda?
- What happens to children when parents divorce?
- Can I report domestic violence?
- What is the punishment for rape in Rwanda?

## Troubleshooting

### Backend Issues
If the backend stops:
```bash
cd backend
venv\Scripts\activate
python run.py
```

### Frontend Issues
If the frontend has errors:
```bash
cd frontend
npm install
npm start
```

### Database Issues
If you need to reset the database:
```bash
cd backend
venv\Scripts\activate
python fix_db.py
```

### Embedding Cache Issues
If semantic search isn't working:
1. Delete `backend/app/data/embeddings_cache.pkl`
2. Restart the backend (it will recompute embeddings)

## Performance Notes

- **First query**: May take 1-2 seconds (embedding computation)
- **Subsequent queries**: < 500ms
- **Document analysis**: 2-5 seconds depending on file size
- **Baseline evaluation**: 30-60 seconds (runs 50 queries twice)

## Default Configuration

- **Retrieval mode**: Semantic
- **Embedding model**: all-MiniLM-L6-v2
- **Similarity threshold**: 0.30
- **Guest query limit**: 3
- **Max document size**: 5MB
- **Supported formats**: PDF, TXT

## Next Steps

1. **Test all features** using the sample questions above
2. **Create an admin account** to access admin dashboard
3. **Try document analysis** with sample legal documents
4. **Run baseline evaluation** to see performance metrics
5. **Expand the dataset** to reach 300+ entries (currently 99)

## Support

For issues or questions:
1. Check the logs in the backend terminal
2. Check the browser console for frontend errors
3. Review IMPLEMENTATION_SUMMARY.md for technical details
4. Check requirements.md and design.md for specifications

---

**Status**: ✅ System is fully operational and ready for testing!
