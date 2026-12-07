import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 so the app is reachable from outside a Docker container.
    # The Dockerfile sets FLASK_DEBUG=0 so the interactive debugger is never
    # exposed from the image.
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG", "1") == "1")
