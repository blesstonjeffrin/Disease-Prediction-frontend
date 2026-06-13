import os
import secrets

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))
    SESSION_TYPE = 'filesystem'
    SESSION_FILE_DIR = os.path.join(os.path.dirname(__file__), 'flask_session')
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    DATABASE = os.path.join(os.path.dirname(__file__), 'health_assistant.db')
    ML_MODELS_DIR = os.path.join(os.path.dirname(__file__), 'ml', 'models')
    REPORTS_DIR = os.path.join(os.path.dirname(__file__), 'reports')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
