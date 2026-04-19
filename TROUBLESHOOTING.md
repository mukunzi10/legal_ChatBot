# Troubleshooting Guide

## Common Errors and Solutions

### 1. ERR_CONNECTION_REFUSED

**Error**: `Failed to load resource: net::ERR_CONNECTION_REFUSED`

**Cause**: Backend is not running or not accessible on port 5000

**Solution**:
```bash
# Check if backend is running
cd backend
venv\Scripts\activate
python run.py
```

**Verify**: Open http://localhost:5000 in your browser - you should see a response (not an error page)

---

### 2. 403 FORBIDDEN on /api/chat/query

**Error**: `Failed to load resource: the server responded with a status of 403 (FORBIDDEN)`

**Cause**: Guest query limit reached (3 queries per session)

**Solution**:
1. **Register for unlimited access**: Click "Register" button
2. **Or start a new session**: Refresh the page to get 3 more queries
3. **Or login**: If you already have an account

**Guest Limits**:
- Guests get 3 free queries per session
- After 3 queries, you must register or login
- This is by design (see Requirement 7)

---

### 3. 422 UNPROCESSABLE ENTITY on /api/chat/save

**Error**: `Failed to load resource: the server responded with a status of 422 (UNPROCESSABLE ENTITY)`

**Cause**: Trying to auto-save a guest session (guests can't save sessions)

**Solution**: This is expected behavior for guest users. To save sessions:
1. Register for an account
2. Login
3. Your sessions will auto-save after the first query

**Note**: This error is harmless and doesn't affect functionality. The frontend now handles it gracefully.

---

### 4. Backend Won't Start

**Error**: Various Python errors on startup

**Solutions**:

#### Missing Dependencies
```bash
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

#### Database Issues
```bash
cd backend
venv\Scripts\activate
python fix_db.py
```

#### Port Already in Use
```bash
# Find process using port 5000
netstat -ano | findstr :5000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Or change port in run.py
```

---

### 5. Frontend Won't Start

**Error**: npm errors or blank page

**Solutions**:

#### Missing Dependencies
```bash
cd frontend
npm install
```

#### Port Already in Use
```bash
# Frontend will prompt to use a different port
# Press 'Y' to use port 3001 instead
```

#### Clear Cache
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm start
```

---

### 6. Semantic Search Not Working

**Error**: All queries return "No results found"

**Cause**: Embeddings not computed or corrupted

**Solution**:
```bash
# Delete embedding cache
cd backend
rm app/data/embeddings_cache.pkl

# Restart backend (will recompute embeddings)
venv\Scripts\activate
python run.py
```

**Wait**: First startup takes 2-3 minutes to compute embeddings

---

### 7. Document Analysis Fails

**Error**: "Failed to extract text" or "Unsupported file format"

**Solutions**:

#### Check File Format
- Only PDF and TXT files are supported
- Max file size: 5MB

#### Install PyMuPDF
```bash
cd backend
venv\Scripts\activate
pip install PyMuPDF
```

#### Check File Permissions
- Ensure the file is not corrupted
- Try a different file

---

### 8. No Judicial Cases Showing

**Cause**: You're logged in as a citizen

**Solution**: Judicial cases are only shown for:
- Law Students
- Legal Professionals

To see cases:
1. Logout
2. Go to "Select Role" page
3. Choose "Law Student" or "Legal Professional"
4. Login or continue as guest

---

### 9. Document Analysis Button Missing

**Cause**: You're not logged in or your role doesn't have access

**Solution**: Document analysis is only available for:
- Law Students (logged in)
- Legal Professionals (logged in)

To access:
1. Register/Login
2. Select "Law Student" or "Legal Professional" role
3. The 📂 button will appear in the chat input

---

### 10. Admin Dashboard Not Accessible

**Error**: 403 Forbidden or redirected to login

**Cause**: You're not logged in as an admin

**Solution**:
```bash
# Create admin user
cd backend
venv\Scripts\activate
python seed_admin.py
```

Default admin credentials:
- Email: admin@legal.rw
- Password: (check seed_admin.py output)

---

### 11. Baseline Evaluation Fails

**Error**: "Evaluation set not found" or errors during evaluation

**Solutions**:

#### Check Evaluation Set
```bash
# Verify file exists
ls backend/app/data/evaluation_set.json
```

#### Fix Evaluation Set Format
The evaluation set must have:
- At least 50 entries
- Each entry must have: `id`, `query`, `expected_id`, `domain`

#### Run Evaluation
1. Login as admin
2. Go to Admin Dashboard
3. Click "Run Baseline Evaluation"
4. Wait 30-60 seconds

---

### 12. Slow Query Response

**Cause**: First query after startup or embeddings not cached

**Solutions**:

#### First Query
- First query takes 1-2 seconds (normal)
- Subsequent queries < 500ms

#### Check Retrieval Mode
1. Login as admin
2. Go to Admin Dashboard
3. Check current retrieval mode
4. Try switching to "hybrid" or "tfidf" if semantic is slow

#### Recompute Embeddings
```bash
cd backend
rm app/data/embeddings_cache.pkl
venv\Scripts\activate
python run.py
```

---

### 13. CORS Errors

**Error**: "Access-Control-Allow-Origin" errors in browser console

**Cause**: Frontend and backend on different origins

**Solution**: Already configured in backend. If still seeing errors:

1. Check backend CORS settings in `backend/app/__init__.py`
2. Verify frontend proxy in `frontend/package.json`:
   ```json
   "proxy": "http://localhost:5000"
   ```
3. Restart both frontend and backend

---

### 14. JWT Token Expired

**Error**: Automatically redirected to login

**Cause**: JWT token expired (default: 8 hours)

**Solution**: This is normal behavior. Just login again.

To change expiry:
```bash
# Edit backend/.env
JWT_EXPIRY_HOURS=24  # Change to 24 hours
```

---

### 15. Database Locked Error

**Error**: "database is locked" (SQLite)

**Cause**: Multiple processes accessing database

**Solution**:
```bash
# Stop all Python processes
taskkill /F /IM python.exe

# Restart backend
cd backend
venv\Scripts\activate
python run.py
```

---

## Quick Diagnostics

### Check Backend Status
```bash
# Test backend API
curl http://localhost:5000/api/auth/me
```

### Check Frontend Status
```bash
# Open browser console (F12)
# Look for errors in Console tab
# Check Network tab for failed requests
```

### Check Database
```bash
cd backend
venv\Scripts\activate
python -c "from app import db, create_app; app = create_app(); app.app_context().push(); print('DB OK')"
```

### Check Embeddings
```bash
cd backend
ls app/data/embeddings_cache.pkl
# If file exists, embeddings are cached
```

---

## Getting Help

If none of these solutions work:

1. **Check the logs**: Look at backend terminal output for errors
2. **Check browser console**: Press F12 and look for errors
3. **Review documentation**:
   - `IMPLEMENTATION_SUMMARY.md` - Technical details
   - `QUICK_START.md` - Usage guide
   - `README.md` - Overview
4. **Check requirements**: `.kiro/specs/rwandan-legal-ai-enhancement/requirements.md`

---

## Prevention Tips

### Before Starting
1. ✅ Activate virtual environment
2. ✅ Install all dependencies
3. ✅ Create .env file
4. ✅ Check ports 5000 and 3000 are free

### During Development
1. ✅ Keep backend running in one terminal
2. ✅ Keep frontend running in another terminal
3. ✅ Don't close terminals accidentally
4. ✅ Save work frequently

### After Changes
1. ✅ Restart backend after Python code changes
2. ✅ Frontend auto-reloads after React changes
3. ✅ Clear browser cache if UI looks broken
4. ✅ Delete embeddings cache after dataset changes

---

## Status Indicators

### Backend is Running ✅
- Terminal shows: "Running on http://127.0.0.1:5000"
- No errors in terminal
- Can access http://localhost:5000

### Frontend is Running ✅
- Terminal shows: "webpack compiled successfully"
- Browser opens automatically
- Can access http://localhost:3000

### System is Healthy ✅
- Backend responds to queries
- Frontend shows chat interface
- No errors in browser console
- Queries return results in < 1 second

---

## Emergency Reset

If everything is broken:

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

# 4. Reset database (optional)
cd ../backend
python fix_db.py

# 5. Start fresh
python run.py
# In new terminal:
cd ../frontend
npm start
```

This should fix 99% of issues!
