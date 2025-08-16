FROM python:3.11-slim

# Install system dependencies for audio
RUN apt-get update && apt-get install -y \
    libasound2 \
    libpulse0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Set Python path
ENV PYTHONPATH=/app

# Run the web application
CMD ["python", "app/web_app.py"]
