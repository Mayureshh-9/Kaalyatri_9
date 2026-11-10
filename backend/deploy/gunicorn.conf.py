# Gunicorn settings for production. Start with:  gunicorn -c deploy/gunicorn.conf.py "app:app"
# Run from the backend folder, with the virtual environment active.
import multiprocessing

bind = "127.0.0.1:8000"  # Only nginx talks to this port. Never expose it publicly.
workers = min(4, multiprocessing.cpu_count() * 2 + 1)
threads = 2
timeout = 60
graceful_timeout = 30
accesslog = "-"  # Written to the systemd journal.
errorlog = "-"
capture_output = True
forwarded_allow_ips = "127.0.0.1"
