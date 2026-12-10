from flask import Flask

from .config import Config


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    from .jobs import JobManager
    app.jobs = JobManager(app.config["DATA_DIR"], app.config["DEMO_DIR"],
                          start_worker=app.config["START_WORKER"], keep=app.config["KEEP_JOBS"])
    from .routes import bp
    app.register_blueprint(bp)

    @app.context_processor
    def inject():
        return dict(app_name=app.config["APP_NAME"], tagline=app.config["APP_TAGLINE"],
                    token_required=bool(app.config["UPLOAD_TOKEN"]))
    return app
