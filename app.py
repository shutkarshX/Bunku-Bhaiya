import gzip
import os
import secrets
from datetime import timedelta
from flask import Flask, jsonify, request
from werkzeug.routing.exceptions import BuildError

from bunk_calculator import classes_to_leave_display
from routes import (
    auth_bp,
    bot_bp,
    clubs_events_bp,
    dashboard_bp,
    scenarios_bp,
)


def create_app():
    app = Flask(__name__)

    # Secure secret key handling: use env var if provided, or persistent fallback so server restarts don't invalidate sessions
    secret = os.environ.get("SECRET_KEY")
    if not secret or secret == "bunkmaster-local-dev-secret-key-replace-in-production":
        secret = "tein-production-secure-session-key-v2-niet-portal-auth-2026"
    app.secret_key = secret

    # Session persistence (30-day semester persistence so students don't get logged out)
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400  # 24 hours for static files

    app.jinja_env.globals["classes_to_leave_display"] = classes_to_leave_display

    @app.route("/health")
    def health_check():
        return jsonify({"status": "ok", "service": "tein"}), 200

    # Register modular blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(clubs_events_bp)
    app.register_blueprint(scenarios_bp)
    app.register_blueprint(bot_bp)

    # Allow un-prefixed url_for calls in templates and views for backwards compatibility
    for rule in list(app.url_map.iter_rules()):
        if "." in rule.endpoint:
            short = rule.endpoint.split(".", 1)[1]
            if short not in app.view_functions:
                app.add_url_rule(
                    rule.rule,
                    endpoint=short,
                    view_func=app.view_functions[rule.endpoint],
                    methods=rule.methods,
                )

    orig_url_for = app.jinja_env.globals["url_for"]

    def flexible_url_for(endpoint, **values):
        try:
            return orig_url_for(endpoint, **values)
        except BuildError:
            for bp_name in app.blueprints:
                candidate = f"{bp_name}.{endpoint}"
                try:
                    return orig_url_for(candidate, **values)
                except BuildError:
                    pass
            raise

    app.jinja_env.globals["url_for"] = flexible_url_for

    @app.after_request
    def post_process_response(response):
        # 1. Long-term caching for static assets only (CSS, JS, WebP, SVG, PNG, ICO)
        if request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "public, max-age=86400"

        # 2. Gzip compression with strict safeguards (text/CSS/JS/HTML/JSON only, >= 1 KB)
        accept_encoding = request.headers.get("Accept-Encoding", "").lower()
        if "gzip" in accept_encoding and 200 <= response.status_code < 300 and "Content-Encoding" not in response.headers:
            content_type = response.headers.get("Content-Type", "").lower()
            compressible_types = (
                "text/html",
                "text/css",
                "application/javascript",
                "text/javascript",
                "application/json",
                "image/svg+xml",
            )
            if any(t in content_type for t in compressible_types):
                if response.direct_passthrough:
                    response.direct_passthrough = False
                data = response.get_data()
                if len(data) >= 1024:
                    compressed = gzip.compress(data, compresslevel=6)
                    response.set_data(compressed)
                    response.headers["Content-Encoding"] = "gzip"
                    response.headers["Content-Length"] = len(compressed)
                    response.headers["Vary"] = "Accept-Encoding"

        return response

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )
