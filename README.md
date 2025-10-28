# One Piece Theory Explorer 🏴‍☠️

A full-stack web application that scrapes and displays One Piece theories from Reddit's r/OnePiece subreddit. Built with Flask backend, React frontend, and PostgreSQL database.

## 🌟 Features

- **Advanced Reddit Scraping**: Uses PRAW (Python Reddit API Wrapper) with multiple strategies
- **Multiple Search Methods**: Recent posts, hot posts, top posts, and flair-based filtering
- **Rich Data Collection**: Engagement scores, upvote ratios, gilded status, NSFW detection
- **Interactive Frontend**: Category filtering, search functionality, responsive design
- **REST API**: Full-featured backend API with endpoints for posts, stats, and search
- **Docker Containerized**: Easy setup and deployment with Docker Compose

## 🛠️ Tech Stack

- **Backend**: Flask + Python
- **Frontend**: React + JavaScript
- **Database**: PostgreSQL
- **API**: PRAW (Reddit API)
- **Containerization**: Docker + Docker Compose

## 📁 Project Structure

```
op_project/
├── backend/
│   ├── app.py                 # Flask REST API
│   └── Dockerfile.backend     # Backend container config
├── frontend/
│   ├── src/
│   │   ├── App.js            # Main React component
│   │   ├── App.css           # Styling
│   │   └── index.js          # React entry point
│   ├── public/
│   │   └── index.html        # HTML template
│   ├── package.json          # Frontend dependencies
│   └── Dockerfile            # Frontend container config
├── scrapper/
│   └── reddit_scraper.py     # PRAW-based Reddit scraper
├── docker-compose.yaml       # Multi-service orchestration
├── Dockerfile                # Scraper container config
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules
└── README.md                 # This file
```

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose installed
- Reddit API credentials (see setup below)

### 1. Clone and Setup
```bash
git clone https://github.com/l-alae/reddit_scraper.git
cd op_project
```

### 2. Environment Configuration
Copy the example environment file and add your Reddit API credentials:
```bash
cp .env.example .env
```

Edit `.env` with your Reddit API credentials:
```env
# Reddit API Credentials (get from https://reddit.com/prefs/apps)
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=OnePieceTheoryScraper/1.0
REDDIT_USERNAME=your_reddit_username
REDDIT_PASSWORD=your_reddit_password

# Database Configuration
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=onepiece_db
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

### 3. Get Reddit API Credentials
1. Go to https://reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Choose "script" application type
4. Note your `client_id` (under the app name) and `client_secret`

### 4. Start the Application
```bash
# First run (builds images and starts all services)
docker-compose up --build

# Subsequent runs (if no code changes)
docker-compose up
```

### 5. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **Database**: localhost:5432

## 📊 API Endpoints

### Posts
- `GET /api/posts` - Get all posts
- `GET /api/posts?category=recent&limit=20` - Filter by category
- `GET /api/posts?search=luffy` - Search posts
- `GET /api/post/<id>` - Get specific post

### Statistics
- `GET /api/stats` - Get category stats and top authors

## 🔄 Usage Workflows

### Normal Usage
```bash
# Start the full application
docker-compose up

# Stop the application (keeps data)
docker-compose down
```

### Fresh Data Scraping
```bash
# Stop current services
docker-compose down

# Run scraper to get fresh theories
docker-compose up db scraper

# Start full application with new data
docker-compose up
```

### Complete Reset
```bash
# Remove all data and start fresh
docker-compose down -v
docker-compose up --build
```

### Development Workflow
```bash
# After making code changes
docker-compose down
docker-compose up --build
```

## 🎯 Scraper Strategies

The scraper uses 4 different strategies to collect comprehensive theory data:

1. **Recent Theory Search**: Latest 50 posts containing "theory"
2. **Hot Post Filtering**: Scans 100 hot posts for theory keywords
3. **Top Weekly Posts**: Top 30 theory posts from the past week  
4. **Flair-Based Search**: 25 posts with theory/speculation/discussion flairs

**Expected Result**: 80-125 unique theory posts per week

## 🗃️ Database Schema

```sql
CREATE TABLE reddit_posts (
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
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    engagement_score REAL DEFAULT 0,
    gilded INTEGER DEFAULT 0,
    upvote_ratio REAL DEFAULT 0,
    is_nsfw BOOLEAN DEFAULT FALSE
);
```

## 🔧 Configuration

### Docker Services
- **db**: PostgreSQL database with health checks
- **scraper**: Python script for Reddit data collection
- **backend**: Flask REST API server
- **frontend**: React development server

### Environment Variables
All configuration is done through environment variables in `.env` file. See `.env.example` for all available options.

## 🐛 Troubleshooting

### Common Issues

**"column does not exist" errors**
```bash
# The database schema needs updating
docker-compose down
docker-compose up --build
```

**Reddit API authentication errors**
- Verify your Reddit credentials in `.env`
- Check that your Reddit app type is set to "script"
- Ensure your username/password are correct

**Port conflicts**
- Frontend (3000), Backend (5000), Database (5432)
- Change ports in `docker-compose.yaml` if needed

**Container connection issues**
```bash
# Check running containers
docker ps

# View logs for specific service
docker-compose logs backend
docker-compose logs scraper
```

## 📈 Performance

- **Scraping Rate**: ~0.1s delay between requests (Reddit API compliant)
- **Expected Posts**: 80-125 theories per week
- **Database**: Indexed on category, created_at, and score for fast queries
- **API Response**: JSON format with CORS enabled

## 🔒 Security

- Environment variables for all sensitive data
- `.gitignore` prevents credential commits
- CORS configured for local development
- Reddit API rate limiting respected

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up --build`
5. Submit a pull request

## 📄 License

This project is for educational purposes. Please respect Reddit's API terms of service and r/OnePiece community guidelines.

## 🙏 Acknowledgments

- Reddit API and PRAW library
- r/OnePiece community for the amazing theories
- One Piece by Eiichiro Oda

---
*Happy theory hunting! 🏴‍☠️*
