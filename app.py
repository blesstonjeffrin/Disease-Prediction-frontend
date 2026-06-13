"""
AI-Powered Bilingual Healthcare Assistant
Flask Application Entry Point
"""

import os
from flask import Flask, redirect, url_for
from config import Config
from database.db import init_db


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)

    # Ensure required directories exist
    os.makedirs(app.config['ML_MODELS_DIR'], exist_ok=True)
    os.makedirs(app.config['REPORTS_DIR'],   exist_ok=True)
    os.makedirs(app.config['SESSION_FILE_DIR'], exist_ok=True)

    # Initialize database
    init_db()

    # Register blueprints
    from routes.auth   import auth_bp
    from routes.chat   import chat_bp
    from routes.report import report_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(report_bp)

    # Root redirect
    @app.route('/')
    def root():
        return redirect(url_for('auth.login'))

    # Standalone Single-Page Application (SPA)
    from flask import send_file
    @app.route('/spa')
    def spa_frontend():
        return send_file('index.html')

    # Global 404
    @app.errorhandler(404)
    def not_found(e):
        return {"error": "Not found"}, 404

    # Global 500
    @app.errorhandler(500)
    def server_error(e):
        return {"error": "Internal server error"}, 500

    return app


if __name__ == '__main__':
    app = create_app()
    print("\n" + "="*60)
    print("      AI Healthcare Assistant")
    print("      http://127.0.0.1:5000")
    print("="*60 + "\n")
    app.run(debug=True, host='127.0.0.1', port=5000)
