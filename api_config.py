"""
Centralized API Configuration
External backend server: http://192.168.29.195:8080

Add new endpoint constants here as the backend adds more services.
"""

# ── Base URL ───────────────────────────────────────────────────────────────────
API_BASE_URL = 'http://192.168.29.195:8080'

# ── Auth Endpoints ─────────────────────────────────────────────────────────────
API_REGISTER = f'{API_BASE_URL}/auth/register'   # POST  — JSON {username, fullname, age, gender, password}
API_LOGIN    = f'{API_BASE_URL}/auth/token'      # POST  — form-urlencoded {username, password}
API_ME       = f'{API_BASE_URL}/users/me'        # GET   — Bearer token → {id, username, fullname, age, gender}

# ── Chatbot Endpoints ─────────────────────────────────────────────────────────
API_CHAT_START    = f'{API_BASE_URL}/chat/start'
API_CHAT_MESSAGE  = f'{API_BASE_URL}/chat/{{session_id}}/message' # path placeholder
API_CHAT_REPORT   = f'{API_BASE_URL}/chat/{{session_id}}/report'  # path placeholder

# ── Request Settings ──────────────────────────────────────────────────────────
API_TIMEOUT = 10   # seconds

