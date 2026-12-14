"""Root entry point for GreenLeaf Grocers.

Exposes the Flask application for WSGI servers (``app``) and runs the dev
server when executed directly (``python app.py``).

The implementation lives in the ``greenleaf`` package; this module simply
wires it up at the repository root for convenience.
"""
from greenleaf import create_app

app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)