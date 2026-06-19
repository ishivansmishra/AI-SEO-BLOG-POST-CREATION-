# =========================================================
# SEO Blog Creation Tool — Docker Image
# =========================================================
FROM python:3.11-slim

LABEL maintainer="SEO Blog Tool"
LABEL description="AI-powered SEO blog creation pipeline"

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers (for advanced scraping)
RUN playwright install chromium --with-deps || true

# Copy source
COPY . .

# Create directories
RUN mkdir -p data blogs reports

# Expose ports
# FastAPI
EXPOSE 8000
# Streamlit
EXPOSE 8501

# Default: run Streamlit dashboard
CMD ["streamlit", "run", "dashboard.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true"]

# To run FastAPI instead:
# CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
