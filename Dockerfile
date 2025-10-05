# Reddit Music Subreddit Discovery Tool - Dockerfile

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ ./src/

# Create output directory
RUN mkdir -p /app/output

# Set environment to ensure output is unbuffered
ENV PYTHONUNBUFFERED=1

# Default command shows help
ENTRYPOINT ["python", "src/reddit_music_subs.py"]
CMD ["--help"]
