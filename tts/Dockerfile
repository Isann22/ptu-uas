# Use Python 3.10 slim image for better performance
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies for audio processing and TTS
RUN apt-get update && apt-get install -y \
    build-essential \
    libsndfile1 \
    libsox-dev \
    ffmpeg \
    espeak-ng \
    espeak-ng-data \
    libespeak-ng-dev \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Rust compiler for SudachiPy
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"

# Copy requirements first for better Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY tts_phoneme_api_server.py .
COPY config.json .
COPY speakers.pth .

# Create directories for checkpoints and output
RUN mkdir -p checkpoints output

# Copy model checkpoint
COPY checkpoints/ checkpoints/

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser && \
    chown -R ttsuser:ttsuser /app
USER ttsuser

# Expose port for potential web interface
EXPOSE 8000

# Default command
CMD ["python", "tts_normalizer.py", "--help"]