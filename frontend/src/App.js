import React, { useState, useEffect, createContext, useContext } from 'react';
import axios from 'axios';
import './index.css';

const API_BASE = 'http://localhost:8000/api';

// Configure axios for Django CSRF protection
axios.defaults.withCredentials = true;
axios.defaults.xsrfCookieName = 'csrftoken';
axios.defaults.xsrfHeaderName = 'X-CSRFToken';

// Helper function to get CSRF token from cookie
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// Add interceptor to include CSRF token in all requests
axios.interceptors.request.use(
  (config) => {
    const csrftoken = getCookie('csrftoken');
    if (csrftoken) {
      config.headers['X-CSRFToken'] = csrftoken;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Toast Context
const ToastContext = createContext();

const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) throw new Error('useToast must be used within ToastProvider');
  return context;
};

// Toast Provider Component
const ToastProvider = ({ children }) => {
  const [toasts, setToasts] = useState([]);

  const addToast = (message, type = 'info') => {
    const id = Date.now();
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), 3000);
  };

  const toast = {
    success: (msg) => addToast(msg, 'success'),
    error: (msg) => addToast(msg, 'error'),
    info: (msg) => addToast(msg, 'info'),
    warning: (msg) => addToast(msg, 'warning'),
  };

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div className="fixed top-4 right-4 z-50 space-y-2">
        {toasts.map(({ id, message, type }) => (
          <div
            key={id}
            className={`animate-slide-in px-4 py-3 rounded-lg shadow-lg flex items-center space-x-3 min-w-[300px] ${
              type === 'success' ? 'bg-emerald-500 text-white' :
              type === 'error' ? 'bg-red-500 text-white' :
              type === 'warning' ? 'bg-amber-500 text-white' :
              'bg-blue-500 text-white'
            }`}
          >
            <span className="text-xl">
              {type === 'success' ? '✓' : type === 'error' ? '✕' : type === 'warning' ? '⚠' : 'ℹ'}
            </span>
            <span className="font-medium">{message}</span>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

// Main App Component
function AppContent() {
  const [posts, setPosts] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [currentUser, setCurrentUser] = useState(null);
  const [newPostContent, setNewPostContent] = useState('');
  const [loading, setLoading] = useState(true);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState('login');
  const toast = useToast();

  useEffect(() => {
    initializeApp();
  }, []);

  const initializeApp = async () => {
    // Fetch CSRF token first
    try {
      await axios.get(`${API_BASE}/auth/csrf/`);
    } catch (err) {
      console.log('CSRF token fetch failed, continuing anyway');
    }
    
    // Then check authentication
    checkAuth();
    fetchPosts();
    fetchLeaderboard();
  };

  const checkAuth = async () => {
    try {
      const res = await axios.get(`${API_BASE}/auth/user/`);
      setCurrentUser(res.data);
    } catch (err) {
      setCurrentUser(null);
    }
  };

  const fetchPosts = async () => {
    try {
      const res = await axios.get(`${API_BASE}/posts/`);
      setPosts(res.data.results || res.data);
      setLoading(false);
    } catch (err) {
      toast.error('Failed to load posts');
      setLoading(false);
    }
  };

  const fetchLeaderboard = async () => {
    try {
      const res = await axios.get(`${API_BASE}/leaderboard/`);
      setLeaderboard(res.data);
    } catch (err) {
      console.error('Error fetching leaderboard');
    }
  };

  const handleCreatePost = async (e) => {
    e.preventDefault();
    if (!currentUser) {
      toast.warning('Please login to create posts');
      setShowAuthModal(true);
      return;
    }
    if (!newPostContent.trim()) {
      toast.warning('Post content cannot be empty');
      return;
    }
    try {
      await axios.post(`${API_BASE}/posts/`, { content: newPostContent });
      setNewPostContent('');
      fetchPosts();
      toast.success('Post created successfully! 🎉');
    } catch (err) {
      toast.error('Failed to create post');
    }
  };

  const handleLikePost = async (postId, isLiked) => {
    if (!currentUser) {
      toast.warning('Please login to like posts');
      setShowAuthModal(true);
      return;
    }
    try {
      const endpoint = isLiked ? 'unlike' : 'like';
      await axios.post(`${API_BASE}/posts/${postId}/${endpoint}/`);
      fetchPosts();
      fetchLeaderboard();
      toast.success(isLiked ? 'Post unliked' : 'Post liked! +5 karma 💖');
    } catch (err) {
      if (err.response?.data?.detail === 'Already liked') {
        toast.info('You already liked this post');
      } else {
        toast.error(`Failed to ${isLiked ? 'unlike' : 'like'} post`);
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40 backdrop-blur-sm bg-white/90">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl flex items-center justify-center">
                <span className="text-white text-xl font-bold">P</span>
              </div>
              <h1 className="text-2xl font-display font-bold bg-gradient-to-r from-primary-600 to-accent-600 bg-clip-text text-transparent">
                Playto Community
              </h1>
            </div>
            <div>
              {currentUser ? (
                <div className="flex items-center space-x-4">
                  <div className="flex items-center space-x-2">
                    <div 
                      className="w-9 h-9 rounded-full flex items-center justify-center text-white font-semibold text-sm"
                      style={{ backgroundColor: currentUser.avatar_color }}
                    >
                      {currentUser.username[0].toUpperCase()}
                    </div>
                    <span className="font-medium text-gray-700">{currentUser.username}</span>
                  </div>
                  <button
                    onClick={async () => {
                      await axios.post(`${API_BASE}/auth/logout/`);
                      setCurrentUser(null);
                      toast.info('Logged out');
                      fetchPosts();
                    }}
                    className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  >
                    Logout
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setShowAuthModal(true)}
                  className="px-6 py-2 bg-gradient-to-r from-primary-500 to-accent-500 text-white font-semibold rounded-lg hover:shadow-lg transition-all duration-200 hover:-translate-y-0.5"
                >
                  Login
                </button>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Posts */}
          <div className="lg:col-span-2 space-y-6">
            {/* Create Post */}
            <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 animate-fade-in">
              <h2 className="text-xl font-display font-bold text-gray-900 mb-4">Create Post</h2>
              {!currentUser && (
                <div className="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-sm text-blue-800">
                    👉 Please{' '}
                    <button
                      onClick={() => setShowAuthModal(true)}
                      className="font-semibold underline hover:text-blue-900"
                    >
                      login
                    </button>{' '}
                    to create posts
                  </p>
                </div>
              )}
              <form onSubmit={handleCreatePost} className="space-y-4">
                <textarea
                  value={newPostContent}
                  onChange={(e) => setNewPostContent(e.target.value)}
                  placeholder={currentUser ? "What's on your mind?" : "Login to create posts..."}
                  disabled={!currentUser}
                  rows="4"
                  className="w-full px-4 py-3 border-2 border-gray-200 rounded-xl focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none disabled:bg-gray-50 disabled:text-gray-500 transition-all"
                />
                <button
                  type="submit"
                  disabled={!currentUser}
                  className="w-full py-3 bg-gradient-to-r from-primary-500 to-accent-500 text-white font-semibold rounded-xl hover:shadow-lg disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 hover:-translate-y-0.5"
                >
                  {currentUser ? 'Post' : 'Login to Post'}
                </button>
              </form>
            </div>

            {/* Posts Feed */}
            <div className="space-y-4">
              {loading ? (
                <div className="flex justify-center items-center h-64">
                  <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500"></div>
                </div>
              ) : posts.length === 0 ? (
                <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-12 text-center">
                  <p className="text-gray-500">No posts yet. Be the first to post!</p>
                </div>
              ) : (
                posts.map((post) => (
                  <Post
                    key={post.id}
                    post={post}
                    currentUser={currentUser}
                    onLike={handleLikePost}
                    onUpdate={() => {
                      fetchPosts();
                      fetchLeaderboard();
                    }}
                    onLoginRequired={() => setShowAuthModal(true)}
                  />
                ))
              )}
            </div>
          </div>

          {/* Right Column - Leaderboard */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 sticky top-24 animate-fade-in">
              <div className="flex items-center space-x-2 mb-6">
                <span className="text-2xl">🏆</span>
                <h2 className="text-xl font-display font-bold text-gray-900">Leaderboard</h2>
              </div>
              <p className="text-sm text-gray-500 mb-4">Top 5 (Last 24h)</p>
              <div className="space-y-3">
                {leaderboard.length === 0 ? (
                  <p className="text-center text-gray-400 py-8">No karma earned yet</p>
                ) : (
                  leaderboard.map((user, idx) => (
                    <div
                      key={user.id}
                      className="flex items-center space-x-3 p-3 rounded-xl hover:bg-gray-50 transition-colors"
                    >
                      <div className="flex-shrink-0 w-8 text-center">
                        <span className="text-xl font-bold text-primary-600">#{idx + 1}</span>
                      </div>
                      <div
                        className="w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold"
                        style={{ backgroundColor: user.avatar_color }}
                      >
                        {user.username[0].toUpperCase()}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-gray-900 truncate">{user.username}</p>
                        <p className="text-sm text-gray-500">{user.karma_24h} karma</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Auth Modal */}
      {showAuthModal && (
        <AuthModal
          mode={authMode}
          onClose={() => setShowAuthModal(false)}
          onSuccess={(user) => {
            setCurrentUser(user);
            setShowAuthModal(false);
            toast.success(`Welcome${authMode === 'login' ? ' back' : ''}, ${user.username}! 👋`);
            fetchPosts();
            fetchLeaderboard();
          }}
          onToggleMode={() => setAuthMode(authMode === 'login' ? 'register' : 'login')}
        />
      )}
    </div>
  );
}

// Post Component
function Post({ post, currentUser, onLike, onUpdate, onLoginRequired }) {
  const [expanded, setExpanded] = useState(false);
  const [postDetail, setPostDetail] = useState(null);
  const [newComment, setNewComment] = useState('');
  const [loadingComments, setLoadingComments] = useState(false);
  const toast = useToast();

  const loadComments = async () => {
    if (!expanded) {
      setLoadingComments(true);
      try {
        const res = await axios.get(`${API_BASE}/posts/${post.id}/`);
        setPostDetail(res.data);
        setExpanded(true);
      } catch (err) {
        toast.error('Failed to load comments');
      } finally {
        setLoadingComments(false);
      }
    } else {
      setExpanded(false);
    }
  };

  const handleCreateComment = async (e) => {
    e.preventDefault();
    if (!currentUser) {
      toast.warning('Please login to comment');
      onLoginRequired();
      return;
    }
    if (!newComment.trim()) {
      toast.warning('Comment cannot be empty');
      return;
    }
    try {
      await axios.post(`${API_BASE}/comments/`, {
        post: post.id,
        content: newComment,
        parent: null,
      });
      setNewComment('');
      const res = await axios.get(`${API_BASE}/posts/${post.id}/`);
      setPostDetail(res.data);
      onUpdate();
      toast.success('Comment added! 💬');
    } catch (err) {
      toast.error('Failed to add comment');
    }
  };

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 animate-slide-up hover:shadow-md transition-shadow">
      {/* Post Header */}
      <div className="flex items-start space-x-3 mb-4">
        <div
          className="w-12 h-12 rounded-full flex items-center justify-center text-white font-semibold flex-shrink-0"
          style={{ backgroundColor: post.author.avatar_color }}
        >
          {post.author.username[0].toUpperCase()}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-gray-900">{post.author.username}</h3>
          <p className="text-sm text-gray-500">{new Date(post.created_at).toLocaleString()}</p>
        </div>
      </div>

      {/* Post Content */}
      <p className="text-gray-800 mb-4 leading-relaxed">{post.content}</p>

      {/* Post Actions */}
      <div className="flex items-center space-x-4 pb-4 border-b border-gray-100">
        <button
          onClick={() => onLike(post.id, post.is_liked)}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-all ${
            post.is_liked
              ? 'bg-red-50 text-red-600 hover:bg-red-100'
              : 'bg-gray-50 text-gray-600 hover:bg-gray-100'
          }`}
        >
          <span className="text-xl">{post.is_liked ? '❤️' : '🤍'}</span>
          <span className="font-medium">{post.like_count}</span>
        </button>
        <button
          onClick={loadComments}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-gray-50 text-gray-600 hover:bg-gray-100 transition-all"
        >
          <span className="text-xl">💬</span>
          <span className="font-medium">{post.comment_count}</span>
          <span className="text-sm">{expanded ? '▲' : '▼'}</span>
        </button>
      </div>

      {/* Comments Section */}
      {expanded && (
        <div className="mt-4 space-y-4">
          {loadingComments ? (
            <div className="flex justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-primary-500"></div>
            </div>
          ) : (
            <>
              {/* Comment Form */}
              <form onSubmit={handleCreateComment} className="flex space-x-2">
                <input
                  type="text"
                  value={newComment}
                  onChange={(e) => setNewComment(e.target.value)}
                  placeholder={currentUser ? 'Write a comment...' : 'Login to comment...'}
                  disabled={!currentUser}
                  className="flex-1 px-4 py-2 border-2 border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:bg-gray-50"
                />
                <button
                  type="submit"
                  disabled={!currentUser}
                  className="px-6 py-2 bg-primary-500 text-white font-medium rounded-lg hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  Comment
                </button>
              </form>

              {/* Comments List */}
              <div className="space-y-3">
                {postDetail && postDetail.comments.length === 0 ? (
                  <p className="text-center text-gray-400 py-4">No comments yet. Be the first!</p>
                ) : (
                  postDetail &&
                  postDetail.comments.map((comment) => (
                    <Comment
                      key={comment.id}
                      comment={comment}
                      postId={post.id}
                      currentUser={currentUser}
                      onUpdate={() => {
                        loadComments();
                        onUpdate();
                      }}
                      onLoginRequired={onLoginRequired}
                    />
                  ))
                )}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

// Comment Component  
function Comment({ comment, postId, currentUser, onUpdate, onLoginRequired, level = 0 }) {
  const [showReplyForm, setShowReplyForm] = useState(false);
  const [replyContent, setReplyContent] = useState('');
  const toast = useToast();

  const handleLike = async () => {
    if (!currentUser) {
      toast.warning('Please login to like comments');
      onLoginRequired();
      return;
    }
    try {
      const endpoint = comment.is_liked ? 'unlike' : 'like';
      await axios.post(`${API_BASE}/comments/${comment.id}/${endpoint}/`);
      onUpdate();
      toast.success(comment.is_liked ? 'Comment unliked' : 'Comment liked! +1 karma 💖');
    } catch (err) {
      toast.error('Failed to like comment');
    }
  };

  const handleReply = async (e) => {
    e.preventDefault();
    if (!currentUser) {
      toast.warning('Please login to reply');
      onLoginRequired();
      return;
    }
    if (!replyContent.trim()) {
      toast.warning('Reply cannot be empty');
      return;
    }
    try {
      await axios.post(`${API_BASE}/comments/`, {
        post: postId,
        parent: comment.id,
        content: replyContent,
      });
      setReplyContent('');
      setShowReplyForm(false);
      onUpdate();
      toast.success('Reply added! 💬');
    } catch (err) {
      toast.error('Failed to add reply');
    }
  };

  return (
    <div className={`${level > 0 ? 'ml-8 border-l-2 border-gray-200 pl-4' : ''}`}>
      <div className="bg-gray-50 rounded-lg p-4">
        <div className="flex items-start space-x-3 mb-2">
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-semibold flex-shrink-0"
            style={{ backgroundColor: comment.author.avatar_color }}
          >
            {comment.author.username[0].toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center space-x-2">
              <h4 className="font-semibold text-gray-900 text-sm">{comment.author.username}</h4>
              <span className="text-xs text-gray-500">{new Date(comment.created_at).toLocaleString()}</span>
            </div>
            <p className="text-gray-700 text-sm mt-1">{comment.content}</p>
          </div>
        </div>

        <div className="flex items-center space-x-3 ml-11">
          <button
            onClick={handleLike}
            className={`flex items-center space-x-1 text-sm px-3 py-1 rounded-lg transition-all ${
              comment.is_liked
                ? 'bg-red-100 text-red-600'
                : 'bg-gray-200 text-gray-600 hover:bg-gray-300'
            }`}
          >
            <span>{comment.is_liked ? '❤️' : '🤍'}</span>
            <span className="font-medium">{comment.like_count}</span>
          </button>
          <button
            onClick={() => {
              if (!currentUser) {
                toast.warning('Please login to reply');
                onLoginRequired();
              } else {
                setShowReplyForm(!showReplyForm);
              }
            }}
            className="text-sm text-gray-600 hover:text-gray-900 font-medium"
          >
            Reply
          </button>
        </div>

        {showReplyForm && (
          <form onSubmit={handleReply} className="mt-3 ml-11 flex space-x-2">
            <input
              type="text"
              value={replyContent}
              onChange={(e) => setReplyContent(e.target.value)}
              placeholder="Write a reply..."
              autoFocus
              className="flex-1 px-3 py-2 text-sm border-2 border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
            <button
              type="submit"
              className="px-4 py-2 text-sm bg-primary-500 text-white font-medium rounded-lg hover:bg-primary-600 transition-colors"
            >
              Reply
            </button>
            <button
              type="button"
              onClick={() => setShowReplyForm(false)}
              className="px-4 py-2 text-sm bg-gray-200 text-gray-700 font-medium rounded-lg hover:bg-gray-300 transition-colors"
            >
              Cancel
            </button>
          </form>
        )}
      </div>

      {comment.replies && comment.replies.length > 0 && (
        <div className="mt-3 space-y-3">
          {comment.replies.map((reply) => (
            <Comment
              key={reply.id}
              comment={reply}
              postId={postId}
              currentUser={currentUser}
              onUpdate={onUpdate}
              onLoginRequired={onLoginRequired}
              level={level + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// Auth Modal Component
function AuthModal({ mode, onClose, onSuccess, onToggleMode }) {
  const [formData, setFormData] = useState({ username: '', password: '', email: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      // Get fresh CSRF token before auth
      await axios.get(`${API_BASE}/auth/csrf/`);
      
      const endpoint = mode === 'login' ? '/auth/login/' : '/auth/register/';
      const res = await axios.post(`${API_BASE}${endpoint}`, formData);
      onSuccess(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || `${mode === 'login' ? 'Login' : 'Registration'} failed`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-8 animate-slide-up">
        <div className="flex justify-between items-start mb-6">
          <div>
            <h2 className="text-2xl font-display font-bold text-gray-900">
              {mode === 'login' ? 'Welcome back' : 'Create account'}
            </h2>
            <p className="text-gray-500 mt-1">
              {mode === 'login' ? 'Login to your account' : 'Join the community'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 text-2xl leading-none"
          >
            ×
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Username</label>
            <input
              type="text"
              value={formData.username}
              onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              required
              className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>

          {mode === 'register' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Email</label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                required
                className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Password</label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              required
              className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-gradient-to-r from-primary-500 to-accent-500 text-white font-semibold rounded-lg hover:shadow-lg disabled:opacity-50 transition-all duration-200 hover:-translate-y-0.5"
          >
            {loading ? 'Please wait...' : mode === 'login' ? 'Login' : 'Sign up'}
          </button>
        </form>

        <div className="mt-6 text-center">
          <p className="text-gray-600 text-sm">
            {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
            <button onClick={onToggleMode} className="text-primary-600 font-semibold hover:text-primary-700">
              {mode === 'login' ? 'Sign up' : 'Login'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  );
}
