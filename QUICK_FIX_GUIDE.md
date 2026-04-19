# Quick Fix Guide - Common Issues

## Issue: "What issue should I fix?"

If you're not seeing a specific error, the system is likely working correctly! The warning about `embeddings.position_ids` is **NORMAL** and can be ignored.

---

## Common Issues & Fixes

### 1. Backend Won't Start

**Symptoms**: Error when running `python run.py`

**Fix**:
```bash
cd backend
venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

---

### 2. Frontend Won't Start

**Symptoms**: npm errors, blank page

**Fix**:
```bash
cd frontend
npm install
npm start
```

---

### 3. "Module not found" Errors

**Symptoms**: ImportError or ModuleNotFoundError

**Fix**:
```bash
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

---

### 4. Gazette Downloads Not Working

**Symptoms**: 404 error when clicking download

**Fix**:
```bash
python fix_common_issues.py
```

Then restart backend.

---

### 5. Database Errors

**Symptoms**: SQLAlchemy errors, table not found

**Fix**:
```bash
cd backend
venv\Scripts\activate
python fix_db.py
```

---

### 6. CORS Errors

**Symptoms**: "Access-Control-Allow-Origin" errors

**Fix**: Already configured. If still seeing errors:
1. Check backend is running on port 5000
2. Check frontend is on port 3000
3. Restart both services

---

### 7. Embeddings Not Loading

**Symptoms**: "No module named 'sentence_transformers'"

**Fix**:
```bash
cd backend
venv\Scripts\activate
pip install sentence-transformers PyMuPDF
```

---

### 8. Guest Query Limit Reached

**Symptoms**: "403 Forbidden" after 3 queries

**Fix**: This is by design! Either:
- Register for an account (unlimited queries)
- Or refresh page for 3 more queries

---

### 9. Document Analysis Not Working

**Symptoms**: "PDF support not available"

**Fix**:
```bash
cd backend
venv\Scripts\activate
pip install PyMuPDF
```

---

### 10. Auto-save Errors (422)

**Symptoms**: 422 error in console

**Fix**: Already fixed! Restart frontend:
```bash
cd frontend
npm start
```

---

## Quick Health Check

Run this to check system status:
```bash
python check_status.py
```

---

## Nuclear Option (Reset Everything)

If nothing works:

```bash
# 1. Stop everything
taskkill /F /IM python.exe
taskkill /F /IM node.exe

# 2. Clean backend
cd backend
rm -rf __pycache__ app/__pycache__ app/*/__pycache__
rm app/data/embeddings_cache.pkl
venv\Scripts\activate
pip install -r requirements.txt

# 3. Clean frontend
cd ../frontend
rm -rf node_modules package-lock.json
npm install

# 4. Start fresh
cd ../backend
python run.py

# In new terminal:
cd frontend
npm start
```

---

## Still Having Issues?

Please provide:
1. **Error message** (exact text or screenshot)
2. **What you were doing** (which page, what action)
3. **Console output** (from terminal or browser console)

Then I can provide a specific fix!

---

## System is Working If:

✅ Backend shows: "Running on http://127.0.0.1:5000"  
✅ Frontend shows: "webpack compiled successfully"  
✅ Can access http://localhost:3000  
✅ Can ask questions and get answers  
✅ Warning about "embeddings.position_ids" (this is NORMAL)

---

## Quick Test

1. Open http://localhost:3000
2. Ask: "What is the punishment for murder?"
3. Should get answer with citations
4. Click "Download Gazette" button
5. Should open/download PDF

If all this works, **your system is fine!** ✅
