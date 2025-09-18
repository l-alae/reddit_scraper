FROM python:3.11-slim

WORKDIR /app

# Install required packages
RUN pip install praw psycopg2-binary python-dotenv

# Copy the script
COPY scrapper/ ./scrapper/
COPY .env ./

CMD ["python", "scrapper/reddit_scraper.py"]
