"""Loaded automatically by gunicorn from the working directory."""


def post_fork(server, worker):
    # Render preloads the app, so the worker starts with a copy of the parent's
    # database connections. Two processes can't share one, so open new ones.
    from app.extensions import db
    from run import app

    with app.app_context():
        db.engine.dispose(close=False)


def post_worker_init(worker):
    # Start background threads only once the worker exists: forking a process
    # that already has running threads can leave the worker frozen on a lock.
    from app import start_scheduler
    from run import app

    start_scheduler(app)
