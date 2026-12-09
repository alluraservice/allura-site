"""
Gunicorn settings for Render. Gunicorn reads this file automatically when it starts in this folder
(a copy sits in public_site/ too, in case the start command runs from there).

Before this file, the site ran with gunicorn's defaults: one worker that handles one request at a time.
While one visitor's form was being saved, every other request waited, which is why pages looked frozen
after Submit during the UAT (D-01). Threads let one worker serve several requests at once.
Change the numbers with the WEB_CONCURRENCY / GUNICORN_THREADS environment variables on Render.
"""
import os

workers = int(os.environ.get('WEB_CONCURRENCY', '1'))      # 1 fits the 512 MB plan; raise on a bigger plan
threads = int(os.environ.get('GUNICORN_THREADS', '8'))
timeout = 120               # seconds before a stuck request is stopped (default was 30)
# Code optimization (Dec 9): the worker is replaced by a fresh one after about 2,000 requests (a page view is
# 10-40 requests, so roughly every 50-150 page views), so memory used by a big upload or download is given back
# and can't build up over days. The jitter spreads the restarts out. Requests that arrive during the few seconds
# a new worker takes to start wait in line; none are lost. Keep workers at 1 on the 512 MB plan.
max_requests = int(os.environ.get('GUNICORN_MAX_REQUESTS', '2000'))
max_requests_jitter = int(os.environ.get('GUNICORN_MAX_REQUESTS_JITTER', '200'))


def post_worker_init(worker):
    """Warm up each new worker before it takes visitors (Code optimization, Dec 9).
    Dash finishes setting up its list of callbacks on the first request it receives. With 8 threads, a fresh worker
    (after a deploy, a Render restart or a max_requests restart) could get several requests at once, and one of them
    could reach the half-ready app and fail (seen once in testing: an Allura Bot update returned an error). One
    internal request here completes that set-up first."""
    try:
        with worker.wsgi.test_client() as client:
            client.get('/_dash-dependencies')
    except Exception as e:                      # never stop the worker from starting
        worker.log.warning(f"Warm-up request failed: {e}")
graceful_timeout = 30
keepalive = 5
