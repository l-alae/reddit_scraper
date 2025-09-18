import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const API_BASE = 'http://localhost:5000/api';

function App() {
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [stats, setStats] = useState(null);

  useEffect(() => {
    fetchPosts();
    fetchStats();
  }, [category]);

  const fetchPosts = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE}/posts`, {
        params: { category, limit: 20 }
      });
      setPosts(response.data.posts);
    } catch (error) {
      console.error('Error fetching posts:', error);
    }
    setLoading(false);
  };

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_BASE}/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE}/search`, {
        params: { q: searchQuery }
      });
      setPosts(response.data.posts);
    } catch (error) {
      console.error('Error searching:', error);
    }
    setLoading(false);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const truncateContent = (content, maxLength = 200) => {
    if (!content) return '';
    return content.length > maxLength ? content.substring(0, maxLength) + '...' : content;
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>🏴‍☠️ One Piece Theories</h1>
        <p>Latest fan theories from the One Piece subreddit</p>
      </header>

      <div className="container">
        {/* Stats Section */}
        {stats && (
          <div className="stats-section">
            <div className="stat-card">
              <h3>{stats.total_posts}</h3>
              <p>Total Theories</p>
            </div>
            <div className="stat-card">
              <h3>{stats.category_stats.recent || 0}</h3>
              <p>Recent Theories</p>
            </div>
            <div className="stat-card">
              <h3>{stats.category_stats.top || 0}</h3>
              <p>Top Theories</p>
            </div>
          </div>
        )}

        {/* Controls */}
        <div className="controls">
          <div className="category-buttons">
            <button 
              className={category === 'all' ? 'active' : ''} 
              onClick={() => setCategory('all')}
            >
              All Theories
            </button>
            <button 
              className={category === 'recent' ? 'active' : ''} 
              onClick={() => setCategory('recent')}
            >
              Recent
            </button>
            <button 
              className={category === 'top' ? 'active' : ''} 
              onClick={() => setCategory('top')}
            >
              Top Voted
            </button>
          </div>

          <form onSubmit={handleSearch} className="search-form">
            <input
              type="text"
              placeholder="Search theories..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <button type="submit">🔍</button>
          </form>
        </div>

        {/* Posts List */}
        <div className="posts-container">
          {loading ? (
            <div className="loading">Loading theories...</div>
          ) : posts.length === 0 ? (
            <div className="no-posts">No theories found</div>
          ) : (
            posts.map(post => (
              <div key={post.id} className="post-card">
                <div className="post-header">
                  <h3 className="post-title">
                    {post.is_spoiler && <span className="spoiler-tag">SPOILER</span>}
                    {post.title}
                  </h3>
                  <div className="post-meta">
                    <span className="author">by u/{post.author}</span>
                    <span className="date">{formatDate(post.created_at)}</span>
                    {post.flair && <span className="flair">{post.flair}</span>}
                  </div>
                </div>
                
                {post.content && (
                  <div className="post-content">
                    {truncateContent(post.content)}
                  </div>
                )}
                
                <div className="post-stats">
                  <span className="upvotes">⬆️ {post.upvotes}</span>
                  <span className="score">📊 {post.score}</span>
                  <span className="comments">💬 {post.num_comments}</span>
                  <span className="category">{post.category}</span>
                </div>
                
                <div className="post-actions">
                  <a href={post.url} target="_blank" rel="noopener noreferrer" className="view-reddit">
                    View on Reddit
                  </a>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
