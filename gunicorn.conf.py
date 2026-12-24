# gunicorn.conf.py
import multiprocessing

# Server socket
bind = "0.0.0.0:8009"

# Workers
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"

# Timeouts
timeout = 30
graceful_timeout = 30
keepalive = 5

max_requests = 1000
max_requests_jitter = 100

# Logging
accesslog = "-"           # stdout
errorlog = "-"
loglevel = "info"

# Performance
preload_app = False