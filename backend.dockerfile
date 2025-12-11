FROM python:3.9-slim

WORKDIR /app

# FIX: Changed 'libgl1-mesa-glx' to 'libgl1' for newer Debian versions
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --upgrade pip

# Install backend libs
COPY requirements.backend.txt .
RUN pip install --no-cache-dir -r requirements.backend.txt

# Download spacy model
RUN python -m spacy download en_core_web_sm

# Copy code & data
COPY . .

# Pre-load Data
COPY data/ /app/data/