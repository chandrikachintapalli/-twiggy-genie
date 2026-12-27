FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["sh","-c","([ -f data/dishes.json ] && python app.py data); uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}"]
