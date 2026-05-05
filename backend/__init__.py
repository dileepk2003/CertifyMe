import os
import logging
from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS

from config import config
from backend.extensions import db, bcrypt, login_manager
from backend.models import User


def create_app(env="default"):
    app = Flask(__name__, static_folder="../sky", static_url_path="/")
    app.config.from_object(config[env])

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    CORS(app, supports_credentials=True, origins=[
        "http://127.0.0.1:5000",
        "http://localhost:5000",
        "http://192.168.0.103:5000"
    ])

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"success": False, "message": "Authentication required."}), 401

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from backend.routes.auth import auth_bp
    from backend.routes.opportunities import opp_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(opp_bp)

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        if path and os.path.exists(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, "admin.html")

    with app.app_context():
        db.create_all()

    return app