FROM python:3.9-slim
WORKDIR /app
# Install basics
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
# Install ONLY frontend libs
COPY requirements.frontend.txt .
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.frontend.txt
# Copy code
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "frontend/streamlit/app.py", "--server.port=8501", "--server.address=0.0.0.0"]