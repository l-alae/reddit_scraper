import praw
import datetime
import os
import psycopg2
from dotenv import load_dotenv
import time
import logging
from prawcore.exceptions import TooManyRequests, ServerError, RequestException

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load env vars
load_dotenv()

# Database configuration
DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "host": os.getenv("POSTGRES_HOST"),
    "port": os.getenv("POSTGRES_PORT"),
}

# Reddit configuration
REDDIT_CONFIG = {
    "client_id": os.getenv("REDDIT_CLIENT_ID"),
    "client_secret": os.getenv("REDDIT_CLIENT_SECRET"),
    "user_agent": os.getenv("REDDIT_USER_AGENT"),
    "username": os.getenv("REDDIT_USERNAME"),
    "password": os.getenv("REDDIT_PASSWORD")
}

# Debug: Print the actual config being used (without sensitive data)
logger.info("🔍 Database Config:")
for key, value in DB_CONFIG.items():
    if key == "password":
        logger.info(f"  {key}: {'*' * len(value) if value else 'None'}")
    else:
        logger.info(f"  {key}: {value}")

logger.info("🔍 Reddit Config:")
for key, value in REDDIT_CONFIG.items():
    if key in ["client_secret", "password"]:
        logger.info(f"  {key}: {'*' * len(value) if value else 'None'}")
    else:
        logger.info(f"  {key}: {value}")


def create_reddit_instance():
    """Create and return a PRAW Reddit instance"""
    try:
        reddit = praw.Reddit(**REDDIT_CONFIG)
        # Test the connection
        logger.info(f"✅ Connected to Reddit as: {reddit.user.me()}")
        return reddit
    except Exception as e:
        logger.error(f"❌ Failed to connect to Reddit: {e}")
        return None


def fetch_theory_posts_praw():
    """Fetch One Piece theory posts using PRAW with multiple strategies"""
    reddit = create_reddit_instance()
    if not reddit:
        return []
    
    all_posts = []
    subreddit = reddit.subreddit("OnePiece")
    
    try:
        # Strategy 1: Search for theory posts (recent)
        logger.info("📡 Fetching recent theory posts...")
        recent_posts = subreddit.search(
            "theory", 
            sort="new", 
            time_filter="week",
            limit=50
        )
        
        for post in recent_posts:
            try:
                parsed_post = parse_praw_post(post, "recent")
                if parsed_post:
                    all_posts.append(parsed_post)
                time.sleep(0.1)  # Be nice to Reddit's API
            except Exception as e:
                logger.warning(f"Error parsing recent post {post.id}: {e}")
                continue
        
        time.sleep(1)
        
        # Strategy 2: Get hot posts and filter for theories
        logger.info("🔥 Fetching hot posts (filtering for theories)...")
        hot_posts = subreddit.hot(limit=100)
        
        for post in hot_posts:
            try:
                # Check if post title or content contains theory-related keywords
                theory_keywords = ["theory", "theories", "speculation", "predict", "hypothesis", "what if"]
                title_lower = post.title.lower()
                
                if any(keyword in title_lower for keyword in theory_keywords):
                    parsed_post = parse_praw_post(post, "hot")
                    if parsed_post and parsed_post["id"] not in [p["id"] for p in all_posts]:
                        all_posts.append(parsed_post)
                
                time.sleep(0.1)
            except Exception as e:
                logger.warning(f"Error parsing hot post {post.id}: {e}")
                continue
        
        time.sleep(1)
        
        # Strategy 3: Get top posts from this week
        logger.info("⭐ Fetching top theory posts from this week...")
        top_posts = subreddit.search(
            "theory",
            sort="top",
            time_filter="week",
            limit=30
        )
        
        for post in top_posts:
            try:
                parsed_post = parse_praw_post(post, "top")
                if parsed_post and parsed_post["id"] not in [p["id"] for p in all_posts]:
                    all_posts.append(parsed_post)
                time.sleep(0.1)
            except Exception as e:
                logger.warning(f"Error parsing top post {post.id}: {e}")
                continue
        
        # Strategy 4: Look for specific theory flairs
        logger.info("🏷️ Fetching posts with theory flairs...")
        try:
            flair_posts = subreddit.search(
                "flair:theory OR flair:speculation OR flair:discussion",
                sort="new",
                time_filter="week",
                limit=25
            )
            
            for post in flair_posts:
                try:
                    parsed_post = parse_praw_post(post, "flair")
                    if parsed_post and parsed_post["id"] not in [p["id"] for p in all_posts]:
                        all_posts.append(parsed_post)
                    time.sleep(0.1)
                except Exception as e:
                    logger.warning(f"Error parsing flair post {post.id}: {e}")
                    continue
        except Exception as e:
            logger.warning(f"Error fetching flair posts: {e}")
        
        logger.info(f"📊 Total unique posts collected: {len(all_posts)}")
        return all_posts
        
    except TooManyRequests:
        logger.error("❌ Rate limited by Reddit. Waiting...")
        time.sleep(60)
        return []
    except (ServerError, RequestException) as e:
        logger.error(f"❌ Reddit API error: {e}")
        return []
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        return []


def parse_praw_post(post, category):
    """Parse a PRAW submission object into our format"""
    try:
        # Get post content
        content = ""
        if hasattr(post, 'selftext') and post.selftext:
            content = post.selftext
        elif hasattr(post, 'url') and post.url:
            content = f"Link: {post.url}"
        
        # Handle deleted/removed posts
        if post.author is None:
            author = "[deleted]"
        else:
            author = str(post.author)
        
        # Get flair text
        flair = ""
        if hasattr(post, 'link_flair_text') and post.link_flair_text:
            flair = post.link_flair_text
        
        # Calculate engagement score
        engagement_score = post.score + (post.num_comments * 2)
        
        return {
            "id": post.id,
            "title": post.title[:500],  # Limit title length
            "author": author,
            "content": content[:3000] if content else "",  # Increased limit for better content
            "url": f"https://reddit.com{post.permalink}",
            "upvotes": post.ups if hasattr(post, 'ups') else post.score,
            "downvotes": post.downs if hasattr(post, 'downs') else 0,
            "score": post.score,
            "num_comments": post.num_comments,
            "created_at": datetime.datetime.fromtimestamp(post.created_utc),
            "category": category,
            "is_spoiler": post.spoiler if hasattr(post, 'spoiler') else False,
            "flair": flair,
            "is_nsfw": post.over_18 if hasattr(post, 'over_18') else False,
            "engagement_score": engagement_score,
            "gilded": post.gilded if hasattr(post, 'gilded') else 0,
            "upvote_ratio": post.upvote_ratio if hasattr(post, 'upvote_ratio') else 0.0
        }
        
    except Exception as e:
        logger.error(f"Error parsing post {post.id}: {e}")
        return None


def init_db():
    """Create enhanced table with new fields"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST'),
            port=os.getenv('POSTGRES_PORT'),
            database=os.getenv('POSTGRES_DB'),
            user=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD'),
            sslmode='disable',
            connect_timeout=10
        )
        logger.info("✅ Database connection successful!")
    except psycopg2.OperationalError as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False
    
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reddit_posts (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            content TEXT,
            url TEXT,
            upvotes INTEGER DEFAULT 0,
            downvotes INTEGER DEFAULT 0,
            score INTEGER DEFAULT 0,
            num_comments INTEGER DEFAULT 0,
            created_at TIMESTAMP,
            category TEXT,
            is_spoiler BOOLEAN DEFAULT FALSE,
            flair TEXT,
            is_nsfw BOOLEAN DEFAULT FALSE,
            engagement_score INTEGER DEFAULT 0,
            gilded INTEGER DEFAULT 0,
            upvote_ratio REAL DEFAULT 0.0,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # Create indexes for better performance
    cur.execute("CREATE INDEX IF NOT EXISTS idx_category ON reddit_posts(category);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON reddit_posts(created_at DESC);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_score ON reddit_posts(score DESC);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_engagement ON reddit_posts(engagement_score DESC);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_flair ON reddit_posts(flair);")
    
    conn.commit()
    cur.close()
    conn.close()
    logger.info("✅ Database schema initialized successfully!")
    return True


def save_to_db(posts):
    """Insert enhanced posts into Postgres with better conflict handling"""
    if not posts:
        logger.warning("No posts to save")
        return
    
    conn_string = f"host={os.getenv('POSTGRES_HOST')} port={os.getenv('POSTGRES_PORT')} dbname={os.getenv('POSTGRES_DB')} user={os.getenv('POSTGRES_USER')} password={os.getenv('POSTGRES_PASSWORD')} sslmode=disable"
    conn = psycopg2.connect(conn_string)
    cur = conn.cursor()
    
    new_posts = 0
    updated_posts = 0
    
    for p in posts:
        try:
            # Check if post exists
            cur.execute("SELECT id, score, num_comments FROM reddit_posts WHERE id = %s", (p["id"],))
            existing = cur.fetchone()
            
            if existing:
                # Update existing post if score or comments changed
                old_score, old_comments = existing[1], existing[2]
                if p["score"] != old_score or p["num_comments"] != old_comments:
                    cur.execute("""
                        UPDATE reddit_posts SET
                            upvotes = %s, downvotes = %s, score = %s, num_comments = %s,
                            engagement_score = %s, upvote_ratio = %s, last_updated = CURRENT_TIMESTAMP,
                            category = %s
                        WHERE id = %s
                    """, (
                        p["upvotes"], p["downvotes"], p["score"], p["num_comments"],
                        p["engagement_score"], p["upvote_ratio"], p["category"], p["id"]
                    ))
                    updated_posts += 1
            else:
                # Insert new post
                cur.execute("""
                    INSERT INTO reddit_posts (
                        id, title, author, content, url, upvotes, downvotes, 
                        score, num_comments, created_at, category, is_spoiler, flair,
                        is_nsfw, engagement_score, gilded, upvote_ratio
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    p["id"], p["title"], p["author"], p["content"], p["url"],
                    p["upvotes"], p["downvotes"], p["score"], p["num_comments"],
                    p["created_at"], p["category"], p["is_spoiler"], p["flair"],
                    p["is_nsfw"], p["engagement_score"], p["gilded"], p["upvote_ratio"]
                ))
                new_posts += 1
                
        except Exception as e:
            logger.error(f"Error saving post {p['id']}: {e}")
            continue
    
    conn.commit()
    cur.close()
    conn.close()
    
    logger.info(f"✅ Database updated: {new_posts} new posts, {updated_posts} updated posts")
    return new_posts, updated_posts


def get_stats():
    """Get statistics about the scraped data"""
    conn_string = f"host={os.getenv('POSTGRES_HOST')} port={os.getenv('POSTGRES_PORT')} dbname={os.getenv('POSTGRES_DB')} user={os.getenv('POSTGRES_USER')} password={os.getenv('POSTGRES_PASSWORD')} sslmode=disable"
    conn = psycopg2.connect(conn_string)
    cur = conn.cursor()
    
    # Total posts
    cur.execute("SELECT COUNT(*) FROM reddit_posts")
    total = cur.fetchone()[0]
    
    # Posts by category
    cur.execute("SELECT category, COUNT(*) FROM reddit_posts GROUP BY category ORDER BY COUNT(*) DESC")
    categories = cur.fetchall()
    
    # Top authors
    cur.execute("""
        SELECT author, COUNT(*) as post_count, AVG(score) as avg_score 
        FROM reddit_posts 
        WHERE author != '[deleted]'
        GROUP BY author 
        ORDER BY post_count DESC 
        LIMIT 5
    """)
    top_authors = cur.fetchall()
    
    # Recent activity
    cur.execute("""
        SELECT DATE(created_at) as date, COUNT(*) as posts
        FROM reddit_posts 
        WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
        GROUP BY DATE(created_at)
        ORDER BY date DESC
    """)
    recent_activity = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return {
        "total": total,
        "categories": categories,
        "top_authors": top_authors,
        "recent_activity": recent_activity
    }


if __name__ == "__main__":
    logger.info("🚀 Starting enhanced One Piece theory scraper with PRAW...")
    
    # Initialize database
    if not init_db():
        logger.error("❌ Failed to initialize database. Exiting.")
        exit(1)
    
    # Fetch posts
    posts = fetch_theory_posts_praw()
    
    if posts:
        # Save to database
        new_posts, updated_posts = save_to_db(posts)
        
        # Show summary by category
        category_summary = {}
        for post in posts:
            category = post["category"]
            if category not in category_summary:
                category_summary[category] = {"count": 0, "avg_score": 0, "total_score": 0}
            category_summary[category]["count"] += 1
            category_summary[category]["total_score"] += post["score"]
        
        for category, data in category_summary.items():
            data["avg_score"] = data["total_score"] / data["count"] if data["count"] > 0 else 0
        
        logger.info("📊 Summary by category:")
        for category, data in category_summary.items():
            logger.info(f"  {category}: {data['count']} posts (avg score: {data['avg_score']:.1f})")
        
        # Get overall stats
        try:
            stats = get_stats()
            logger.info(f"📈 Database totals: {stats['total']} posts")
            logger.info("🏆 Top categories:")
            for cat, count in stats['categories'][:3]:
                logger.info(f"  {cat}: {count} posts")
        except Exception as e:
            logger.warning(f"Could not fetch stats: {e}")
            
        logger.info("✅ Scraping completed successfully!")
    else:
        logger.error("❌ No posts fetched. Check Reddit connection and credentials.")
