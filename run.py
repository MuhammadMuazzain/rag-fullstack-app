# run.py
# Entry point for the Flask backend.
# Run: python run.py

import os
import logging
from dotenv import load_dotenv

load_dotenv()

# Configure logging before app creation
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

from backend import create_app

app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_ENV", "production") == "development"

    print(f"\n🚀 Flask RAG API running at http://{host}:{port}")
    print(f"   Environment : {os.getenv('FLASK_ENV', 'production')}")
    print(f"   Debug mode  : {debug}\n")

    app.run(host=host, port=port, debug=debug)
