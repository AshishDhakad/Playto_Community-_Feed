# 🚀 Quick Start Guide - With Sample Data!

## ✅ What You Get

When you run this app, you'll have:
- ✅ **8 pre-created users** ready to login
- ✅ **10 sample posts** already in the feed
- ✅ **50+ comments** with threaded discussions
- ✅ **Likes and karma** already set up
- ✅ **Active leaderboard** showing top users

**You can immediately start testing without creating accounts!**

---

## 🎯 Two Ways to Start

### Option 1: Automated Setup (Easiest!) ⭐

```bash
# Extract the project
tar -xzf playto-challenge-final.tar.gz
cd playto-challenge-final

# Run the automated setup script
./setup.sh

# This will:
# ✓ Install all dependencies
# ✓ Create the database
# ✓ Add sample users, posts, comments, and likes
# ✓ Everything ready in 2-3 minutes!
```

After setup completes, follow the instructions to start the servers.

---

### Option 2: Manual Setup (Step-by-Step)

#### Step 1: Extract Project
```bash
tar -xzf playto-challenge-final.tar.gz
cd playto-challenge-final
```

#### Step 2: Setup Backend
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Create database and tables
python manage.py makemigrations feed
python manage.py migrate

# Seed with sample data
python manage.py seed_db

# Start backend server
python manage.py runserver
```

✅ Backend running at http://localhost:8000

#### Step 3: Setup Frontend (New Terminal)
```bash
cd frontend

# Install dependencies
npm install

# Start frontend server
npm start
```

✅ Frontend opens automatically at http://localhost:3000

---

## 👥 Pre-Created Test Accounts

After running `python manage.py seed_db`, you'll have these users:

| Username | Email | Password | Has Data? |
|----------|-------|----------|-----------|
| alice | alice@example.com | password123 | ✅ Posts, Comments, Likes |
| bob | bob@example.com | password123 | ✅ Posts, Comments, Likes |
| charlie | charlie@example.com | password123 | ✅ Posts, Comments, Likes |
| diana | diana@example.com | password123 | ✅ Posts, Comments, Likes |
| eve | eve@example.com | password123 | ✅ Posts, Comments, Likes |
| frank | frank@example.com | password123 | ✅ Posts, Comments, Likes |
| grace | grace@example.com | password123 | ✅ Posts, Comments, Likes |
| henry | henry@example.com | password123 | ✅ Posts, Comments, Likes |

**All passwords are: `password123`**

---

## 🎮 How to Use the App

### 1. Login with Existing Account
1. Visit http://localhost:3000
2. Click "Login" button (top right)
3. Enter:
   - Username: `alice`
   - Password: `password123`
4. Click "Login"

✅ You're now logged in as Alice and can see all the existing posts!

### 2. Browse the Feed
- Scroll through posts created by different users
- Click 💬 to expand comments
- See threaded discussions (nested comments)
- Check the leaderboard on the right

### 3. Create Your Own Post
1. Type something in the "Create Post" box
2. Click "Post" button
3. Your post appears at the top of the feed!

### 4. Like Posts and Comments
- Click the heart icon 🤍 on any post
- Watch it turn red ❤️
- See karma increase (+5 for posts, +1 for comments)
- Check the leaderboard update in real-time!

### 5. Add Comments
1. Click 💬 on any post to expand
2. Type a comment in the box
3. Click "Comment"
4. Your comment appears immediately

### 6. Reply to Comments (Threaded)
1. Click "Reply" on any comment
2. Type your reply
3. Click "Reply" button
4. See your reply nested under the original comment

### 7. Check the Leaderboard
- Right sidebar shows Top 5 users
- Based on karma earned in last 24 hours
- Updates automatically as you like content

### 8. Create a New Account
1. Click "Login" → "Sign up"
2. Enter new username, email, password
3. Start posting immediately!

---

## 📊 Sample Data Included

After seeding, you'll have:

- **8 Users**: alice, bob, charlie, diana, eve, frank, grace, henry
- **10 Posts**: Various topics like coding, tech, community
- **50+ Comments**: Including nested replies (threaded discussions)
- **100+ Likes**: Distributed across posts and comments
- **Active Leaderboard**: Showing users with recent karma

**You can immediately test all features without manual setup!**

---

## 🔍 Testing Full CRUD Operations

### CREATE
✅ **Already done**: Sample data created
- Try creating new posts
- Try adding new comments
- Try creating new accounts

### READ
✅ **Already working**: View the feed
- Browse posts
- Expand comments
- Check leaderboard

### UPDATE
✅ **Try it**: Like/unlike
- Click hearts to like/unlike
- Watch karma update

### DELETE
✅ **Try it**: Unlike
- Click red heart to unlike
- Watch counts decrease

---

## 🎯 Common Actions

### Login with Different Users
```
Username: bob
Password: password123
```

### Create a Post as Bob
```
Content: "This is my first post as Bob! Testing the community feed."
Click: "Post"
```

### Like Alice's Post
```
Find a post by Alice
Click: 🤍 (heart icon)
See: ❤️ (turns red)
Toast: "Post liked! +5 karma 💖"
```

### Comment on a Post
```
Click: 💬 (comment icon)
Type: "Great post! I love this feature."
Click: "Comment"
Toast: "Comment added! 💬"
```

### Reply to a Comment
```
Click: "Reply" on any comment
Type: "I agree with you!"
Click: "Reply"
See: Nested reply appears indented
```

---

## 📂 Where is Everything?

### Database
```
playto-challenge-final/backend/db.sqlite3
```

This file contains ALL your data:
- Users
- Posts
- Comments
- Likes
- Karma scores

### View Database Contents

**Option 1: Django Admin**
```bash
# In backend folder
python manage.py createsuperuser
# Create admin account

# Visit: http://localhost:8000/admin
# Login with admin credentials
# Browse all data: Posts, Comments, Likes, Users
```

**Option 2: Django Shell**
```bash
python manage.py shell

>>> from feed.models import Post, Comment, Like
>>> Post.objects.count()
10
>>> Comment.objects.count()
50+
>>> Like.objects.count()
100+
```

---

## 🔄 Reset Database (Start Fresh)

If you want to clear everything and start over:

```bash
cd backend

# Delete database
rm db.sqlite3

# Recreate from scratch
python manage.py migrate
python manage.py seed_db

# Restart backend server
python manage.py runserver
```

---

## ✅ Verification Checklist

After setup, verify everything works:

- [ ] Backend running at http://localhost:8000
- [ ] Frontend running at http://localhost:3000
- [ ] Can see posts in the feed (sample data loaded)
- [ ] Can login with `alice` / `password123`
- [ ] Can create new posts
- [ ] Can add comments
- [ ] Can like/unlike posts
- [ ] Leaderboard shows users with karma
- [ ] Can create new account
- [ ] All CRUD operations work

---

## 🎉 You're Ready!

**Everything is set up and working!**

- ✅ Local database created and populated
- ✅ Sample users, posts, comments ready
- ✅ Beautiful Tailwind CSS UI
- ✅ Full CRUD operations functional
- ✅ Backend ↔ Frontend connected

**No external services needed. Everything runs locally!**

---

## 💡 Pro Tips

1. **Multiple Users**: Open incognito windows to test with different users simultaneously
2. **Check Leaderboard**: Like recent posts to see leaderboard update
3. **Test Threading**: Create deep nested comment threads
4. **Admin Panel**: Create superuser to access Django admin
5. **Database Browser**: Use DB Browser for SQLite to view data

---

## 🐛 Troubleshooting

### Backend won't start
```bash
# Make sure you're in backend folder
cd backend

# Reinstall dependencies
pip install -r requirements.txt

# Re-run migrations
python manage.py migrate
```

### No sample data showing
```bash
# Re-seed the database
cd backend
python manage.py seed_db
```

### Frontend shows errors
```bash
# Make sure backend is running first!
# Check: http://localhost:8000/api/posts/

# Reinstall frontend dependencies
cd frontend
rm -rf node_modules
npm install
```

### Port already in use
```bash
# Backend (use different port)
python manage.py runserver 8001

# Frontend will prompt to use 3001 automatically
```

---

## 📞 Need Help?

Check these files:
- `README.md` - Complete documentation
- `EXPLAINER.md` - Technical deep-dive
- `SETUP_VERIFICATION_GUIDE.md` - Detailed verification steps

---

**Happy coding! 🚀**
