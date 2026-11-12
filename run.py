"""Development entrypoint: python run.py"""
import os

from app import create_app
from app.config import Config

app = create_app()

if __name__ == "__main__":
    # Debug mode (Werkzeug's interactive debugger) is opt-in via FLASK_DEBUG=1
    # and the server only listens on localhost unless HOST says otherwise.
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=Config.DEBUG,
    )
