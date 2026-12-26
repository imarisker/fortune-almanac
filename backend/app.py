import datetime
import os
from pathlib import Path

from flask import Flask, send_from_directory
from flask_cors import CORS

from config import SECRET_KEY
from database import close_db, init_db
from routes_admin import admin_bp
from routes_misc import misc_bp
from routes_oracle import oracle_bp

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
STATIC_DIR = ROOT_DIR / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
app.secret_key = SECRET_KEY
app.permanent_session_lifetime = datetime.timedelta(days=30)
app.teardown_appcontext(close_db)

cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
CORS(app, origins=cors_origins)

app.register_blueprint(oracle_bp)
app.register_blueprint(misc_bp)
app.register_blueprint(admin_bp)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def serve_frontend_assets(filename):
    if filename in {"index.html", "style.css", "main.js", "og-cover.png", "og-cover.svg"}:
        return send_from_directory(FRONTEND_DIR, filename)
    return ("Not Found", 404)


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5003")))
