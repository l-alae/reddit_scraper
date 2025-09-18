from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

DB_CONFIG = {
    "host": os.getenv('POSTGRES_HOST'),
    "port": os.getenv('POSTGRES_PORT'),
    "database": os.getenv('POSTGRES_DB'),
    "user": os.getenv('POSTGRES_USER'),
    "password": os.getenv('POSTGRES_PASSWORD')
}

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)

@app.route('/api/posts', methods=['GET'])
def get_posts():
    """Get posts with optional filtering"""
    category = request.args.get('category', 'all')  # 'recent', 'top', 'hot', 'flair', or 'all'
    limit = int(request.args.get('limit', 20))
    sort_by = request.args.get('sort', 'created_at')  # 'created_at', 'score', 'engagement_score'
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Build the query based on parameters
    if category == 'all':
        query = f"""
            SELECT id, title, author, content, url, upvotes, score, 
                   num_comments, created_at, category, is_spoiler, flair,
                   engagement_score, gilded, upvote_ratio, is_nsfw
            FROM reddit_posts 
            ORDER BY {sort_by} DESC 
            LIMIT %s
        """
        cur.execute(query, (limit,))
    else:
        query = f"""
            SELECT id, title, author, content, url, upvotes, score, 
                   num_comments, created_at, category, is_spoiler, flair,
                   engagement_score, gilded, upvote_ratio, is_nsfw
            FROM reddit_posts 
            WHERE category = %s
            ORDER BY {sort_by} DESC 
            LIMIT %s
        """
        cur.execute(query, (category, limit))
    
    posts = []
    for row in cur.fetchall():
        posts.append({
            'id': row[0],
            'title': row[1],
            'author': row[2],
            'content': row[3],
            'url': row[4],
            'upvotes': row[5],
            'score': row[6],
            'num_comments': row[7],
            'created_at': row[8].isoformat() if row[8] else None,
            'category': row[9],
            'is_spoiler': row[10],
            'flair': row[11],
            'engagement_score': row[12],
            'gilded': row[13],
            'upvote_ratio': row[14],
            'is_nsfw': row[15]
        })
    
    cur.close()
    conn.close()
    
    return jsonify({
        'posts': posts,
        'count': len(posts),
        'category': category,
        'sort_by': sort_by
    })

@app.route('/api/post/<post_id>', methods=['GET'])
def get_post_detail(post_id):
    """Get detailed view of a single post"""
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT id, title, author, content, url, upvotes, downvotes, score, 
               num_comments, created_at, category, is_spoiler, flair
        FROM reddit_posts 
        WHERE id = %s
    """, (post_id,))
    
    row = cur.fetchone()
    if not row:
        return jsonify({'error': 'Post not found'}), 404
    
    post = {
        'id': row[0],
        'title': row[1],
        'author': row[2],
        'content': row[3],
        'url': row[4],
        'upvotes': row[5],
        'downvotes': row[6],
        'score': row[7],
        'num_comments': row[8],
        'created_at': row[9].isoformat() if row[9] else None,
        'category': row[10],
        'is_spoiler': row[11],
        'flair': row[12]
    }
    
    cur.close()
    conn.close()
    
    return jsonify(post)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get basic statistics"""
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Total posts
    cur.execute("SELECT COUNT(*) FROM reddit_posts")
    total_posts = cur.fetchone()[0]
    
    # Posts by category
    cur.execute("SELECT category, COUNT(*) FROM reddit_posts GROUP BY category")
    category_stats = dict(cur.fetchall())
    
    # Top authors
    cur.execute("""
        SELECT author, COUNT(*) as post_count, AVG(score) as avg_score
        FROM reddit_posts 
        GROUP BY author 
        ORDER BY post_count DESC 
        LIMIT 5
    """)
    top_authors = [
        {'author': row[0], 'post_count': row[1], 'avg_score': float(row[2])}
        for row in cur.fetchall()
    ]
    
    cur.close()
    conn.close()
    
    return jsonify({
        'total_posts': total_posts,
        'category_stats': category_stats,
        'top_authors': top_authors
    })

@app.route('/api/search', methods=['GET'])
def search_posts():
    """Search posts by title or content"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Query parameter required'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT id, title, author, content, url, upvotes, score, 
               num_comments, created_at, category, is_spoiler, flair
        FROM reddit_posts 
        WHERE title ILIKE %s OR content ILIKE %s
        ORDER BY score DESC 
        LIMIT 20
    """, (f'%{query}%', f'%{query}%'))
    
    posts = []
    for row in cur.fetchall():
        posts.append({
            'id': row[0],
            'title': row[1],
            'author': row[2],
            'content': row[3][:200] + '...' if len(row[3]) > 200 else row[3],
            'url': row[4],
            'upvotes': row[5],
            'score': row[6],
            'num_comments': row[7],
            'created_at': row[8].isoformat() if row[8] else None,
            'category': row[9],
            'is_spoiler': row[10],
            'flair': row[11]
        })
    
    cur.close()
    conn.close()
    
    return jsonify({
        'posts': posts,
        'count': len(posts),
        'query': query
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
