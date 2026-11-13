import os
from flask import Flask
from werkzeug.routing.exceptions import BuildError

from bunk_calculator import classes_to_leave_display
from routes import (
    auth_bp,
    clubs_events_bp,
    dashboard_bp,
    scenarios_bp,
)


def create_app():
    app = Flask(__name__)

    app.secret_key = os.environ.get(
        "SECRET_KEY",
        "bunkmaster-local-dev-secret-key-replace-in-production",
    )

    app.jinja_env.globals["classes_to_leave_display"] = classes_to_leave_display

    # Register modular blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(clubs_events_bp)
    app.register_blueprint(scenarios_bp)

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

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )
