FROM python:3.11-slim
WORKDIR /app

# Install system dependencies for LightGBM
RUN apt-get update && apt-get install -y libgomp1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "main.py"]