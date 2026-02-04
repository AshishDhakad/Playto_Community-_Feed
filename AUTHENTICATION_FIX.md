# 🔧 Authentication & CRUD Fix Guide

## 🚨 Problem: Cannot Like, Post, or Comment After Login

This happens due to CSRF token and session issues between frontend and backend.

---

## ✅ COMPLETE FIX - Follow These Steps

### Step 1: Update Backend Settings

Make sure `backend/playto_backend/settings.py` has these settings:

```python
# CORS Configuration
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True

# CSRF Configuration
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Cookie Configuration
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False  # JavaScript needs to read this
SESSION_COOKIE_SECURE = False  # True only for HTTPS
CSRF_COOKIE_SECURE = False
```

### Step 2: Restart Backend

```bash
# Stop the backend server (Ctrl+C)
# Then restart it
cd backend
python manage.py runserver
```

### Step 3: Clear Browser Data

**VERY IMPORTANT!**

1. Open Chrome/Firefox DevTools (F12)
2. Go to "Application" tab (Chrome) or "Storage" tab (Firefox)
3. Click "Cookies" → "http://localhost:3000"
4. Click "Clear all" or delete all cookies
5. Also clear "http://localhost:8000" cookies
6. Close DevTools

**OR** Open in Incognito/Private window

### Step 4: Hard Refresh Frontend

```bash
# In browser, do HARD refresh
# Windows/Linux: Ctrl + Shift + R
# Mac: Cmd + Shift + R

# OR restart frontend server
cd frontend
# Stop server (Ctrl+C)
npm start
```

### Step 5: Test Step-by-Step

1. **Open browser** at http://localhost:3000
2. **Open DevTools** (F12) → "Network" tab
3. **Click Login** button
4. **Enter credentials**: alice / password123
5. **Click Login**
6. **Check Network tab**: Should see POST to `/api/auth/login/` with status 200
7. **Check Application → Cookies**: Should see `sessionid` and `csrftoken`
8. **Try to create a post**:
   - Type in the post box
   - Click "Post"
   - Check Network tab: Should see POST to `/api/posts/` with status 201
   - If you see 403: CSRF token issue
   - If you see 401: Not authenticated

---

## 🔍 Debugging Checklist

### Backend Check
```bash
# Make sure backend is running
curl http://localhost:8000/api/posts/
# Should return JSON with posts

# Check CSRF endpoint
curl http://localhost:8000/api/auth/csrf/
# Should return {"csrfToken": "..."}
```

### Frontend Check
```javascript
// Open browser console (F12 → Console)
// Check if axios is configured:
console.log(axios.defaults.withCredentials)
// Should be: true

// Check cookies:
document.cookie
// After login, should include: sessionid=...; csrftoken=...
```

### Network Check
Open DevTools → Network tab:

**After Login:**
- POST `/api/auth/login/` → Status 200 ✅
- Response includes user data ✅
- Cookies set: sessionid, csrftoken ✅

**When Creating Post:**
- POST `/api/posts/` → Status 201 ✅
- Request Headers include:
  - `Cookie: sessionid=...; csrftoken=...` ✅
  - `X-CSRFToken: ...` ✅

**If you see 403 Forbidden:**
❌ CSRF token missing or invalid
- Clear cookies and try again
- Check browser console for errors

**If you see 401 Unauthorized:**
❌ Not logged in
- Login again
- Check sessionid cookie exists

---

## 🛠️ Common Issues & Solutions

### Issue 1: 403 Forbidden on POST requests

**Cause**: CSRF token not being sent

**Fix**:
```bash
# 1. Clear ALL browser cookies (DevTools → Application → Clear)
# 2. Restart backend
cd backend
python manage.py runserver

# 3. Hard refresh frontend (Ctrl+Shift+R)
# 4. Try again
```

### Issue 2: Login works but can't create posts

**Cause**: Session cookie not persisting

**Fix**:
```javascript
// Check axios configuration in App.js
axios.defaults.withCredentials = true;  // Must be true

// Check cookies in DevTools
// Should see: sessionid and csrftoken
```

### Issue 3: "Not authenticated" error

**Cause**: Session expired or cookies blocked

**Fix**:
1. Check browser settings allow cookies
2. Clear cookies and login again
3. Check backend terminal for errors
4. Try incognito window

### Issue 4: Can read but can't write

**Cause**: CSRF token issue

**Fix**:
```bash
# Update settings.py to allow JavaScript to read CSRF cookie
CSRF_COOKIE_HTTPONLY = False  # This is key!

# Restart backend
python manage.py runserver
```

---

## 📝 Complete Testing Procedure

### Test 1: Check Backend is Working
```bash
# Terminal
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"password123"}' \
  -c cookies.txt

# Should return user data
# cookies.txt should have sessionid and csrftoken
```

### Test 2: Check Frontend Can Login
```
1. Open http://localhost:3000
2. Open DevTools (F12) → Network tab
3. Click Login
4. Enter: alice / password123
5. Click Login
6. Check Network: POST /api/auth/login/ → 200 OK
7. Check Application → Cookies: sessionid and csrftoken exist
```

### Test 3: Check Can Create Post
```
1. After login, type in post box: "Test post"
2. Click "Post"
3. Check Network: POST /api/posts/ → 201 Created
4. If 403: Clear cookies and restart
5. If 401: Login again
6. Post should appear in feed
```

### Test 4: Check Can Like
```
1. Click heart icon on any post
2. Check Network: POST /api/posts/1/like/ → 200 OK
3. Heart should turn red
4. Toast notification: "Post liked! +5 karma"
5. If 403: CSRF issue, restart everything
```

---

## 🔄 Nuclear Option - Full Reset

If nothing works, do complete reset:

```bash
# 1. Stop both servers (Ctrl+C in both terminals)

# 2. Delete database
cd backend
rm db.sqlite3

# 3. Recreate database
python manage.py migrate
python manage.py seed_db

# 4. Clear browser completely
# - Clear all cookies
# - Clear cache
# - Or use incognito window

# 5. Restart backend
python manage.py runserver

# 6. Restart frontend
cd ../frontend
npm start

# 7. Test in browser
# - Open http://localhost:3000
# - Login with alice / password123
# - Try creating a post
```

---

## ✅ Verification Steps

After fixing, verify everything works:

- [ ] Backend running at http://localhost:8000
- [ ] Frontend running at http://localhost:3000
- [ ] Can visit http://localhost:8000/api/posts/ and see JSON
- [ ] Can login at frontend
- [ ] Can see sessionid and csrftoken in cookies (DevTools)
- [ ] Can create new post
- [ ] Can add comment
- [ ] Can like post (heart turns red)
- [ ] Can like comment
- [ ] Leaderboard updates
- [ ] Can logout and login again

---

## 🎯 Working Configuration Summary

**Backend (settings.py):**
```python
CORS_ALLOW_CREDENTIALS = True
CSRF_COOKIE_HTTPONLY = False  # Key!
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
```

**Frontend (App.js):**
```javascript
axios.defaults.withCredentials = true;
axios.defaults.xsrfCookieName = 'csrftoken';
axios.defaults.xsrfHeaderName = 'X-CSRFToken';

// Plus CSRF interceptor
```

**Cookies After Login:**
- sessionid=...
- csrftoken=...

**Request Headers on POST:**
- Cookie: sessionid=...; csrftoken=...
- X-CSRFToken: ...

---

## 💡 Quick Tips

1. **Always use http://localhost:3000** (not 127.0.0.1)
2. **Clear cookies** when things break
3. **Check Network tab** to see actual requests
4. **Use incognito** to test fresh session
5. **Restart both servers** after config changes

---

## 🆘 Still Not Working?

Check browser console for errors:
```javascript
// Console should NOT show:
- CORS errors
- CSRF errors
- 403 Forbidden
- 401 Unauthorized

// If you see these, backend/frontend not configured correctly
```

Check backend terminal for errors:
```
# Should NOT see:
- CSRF verification failed
- Forbidden (CSRF token missing)
- 403 errors

# If you see these, settings.py needs fixing
```

---

**After following this guide, everything should work!** 🎉
