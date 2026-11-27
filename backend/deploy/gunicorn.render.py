# Gunicorn settings for Render. Render routes public traffic to $PORT through its own proxy.
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
# Two workers fit comfortably in the 512 MB of Render's free and Starter plans.
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = 4
timeout = 60
graceful_timeout = 30
# Replaces the worker now and then, so memory left fragmented by image work is handed back.
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
capture_output = True
# Render's proxy is the only thing that can reach the app, so its forwarded headers are trusted.
forwarded_allow_ips = "*"
