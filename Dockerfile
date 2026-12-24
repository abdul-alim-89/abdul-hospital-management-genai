
# FROM python:3.10-slim

# WORKDIR /app

# COPY requirements.txt .

# RUN pip install --no-cache-dir -r requirements.txt

# COPY . .

# EXPOSE 8000

# # CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
# CMD ["gunicorn", "-c", "gunicorn.conf.py", "main:app"]

FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8009 8080

# Start Chainlit and FastAPI
CMD ["sh", "-c", "chainlit run frontend/app.py --host 0.0.0.0 --port 8080 & gunicorn -c gunicorn.conf.py main:app"]

