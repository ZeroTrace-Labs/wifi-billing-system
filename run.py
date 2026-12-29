import threading
import time

from app import create_app
from app.access import sync_router
from app.payments import refresh_recent

app = create_app()


def maintain(interval=30):
    """Settle pending payments and remove expired devices from the router."""
    while True:
        try:
            with app.app_context():
                refresh_recent()
                sync_router()
        except Exception:
            app.logger.exception("Maintenance failed")
        time.sleep(interval)


if __name__ == "__main__":
    threading.Thread(target=maintain, daemon=True).start()
    app.run(host="127.0.0.1", port=5000)
