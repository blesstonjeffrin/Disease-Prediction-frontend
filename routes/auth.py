"""
Authentication Routes — External API Integration
Handles: Login, Register, Logout, Language preference
All credential verification is delegated to: http://192.168.29.195:8080
"""

import requests
from functools import wraps
from flask import Blueprint, request, session, redirect, url_for, render_template, flash, jsonify
from database.db import get_or_create_local_user, get_user_by_id, update_user_language
from api_config import API_LOGIN, API_REGISTER, API_ME, API_TIMEOUT

auth_bp = Blueprint('auth', __name__)


# ─── Login Required Decorator ─────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Authentication required'}), 401
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    """Return current logged-in user dict or None."""
    if 'user_id' in session:
        row = get_user_by_id(session['user_id'])
        return dict(row) if row else None
    return None


# ─── Register ─────────────────────────────────────────────────────────────────

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('chat.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')
        full_name = request.form.get('full_name', '').strip()
        age_str = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()

        # Client-side / server-side validation
        errors = []
        if not username or len(username) < 3:
            errors.append("Username must be at least 3 characters.")
        if not password or len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if not full_name:
            errors.append("Full Name is required.")
        if not age_str:
            errors.append("Age is required.")
        else:
            try:
                age = int(age_str)
                if age <= 0:
                    errors.append("Age must be a positive number.")
            except ValueError:
                errors.append("Age must be a valid number.")
        if not gender:
            errors.append("Gender is required.")

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html', form_data=request.form.to_dict())

        # ── Call external API ──────────────────────────────────────────────────
        try:
            resp = requests.post(
                API_REGISTER,
                json={
                    'username': username,
                    'fullname': full_name,
                    'age': age,
                    'gender': gender,
                    'password': password
                },
                timeout=API_TIMEOUT
            )

            if resp.status_code == 201:
                flash("Registration successful! Please sign in.", "success")
                return redirect(url_for('auth.login'))

            # Handle API validation / conflict errors
            try:
                err_data = resp.json()
            except Exception:
                err_data = {}

            if resp.status_code == 422:
                # FastAPI validation errors
                detail = err_data.get('detail', [])
                if isinstance(detail, list):
                    for item in detail:
                        flash(item.get('msg', 'Validation error.'), 'danger')
                else:
                    flash(str(detail), 'danger')
            elif resp.status_code == 400:
                flash(err_data.get('detail', 'Username already taken.'), 'danger')
            else:
                flash(f"Registration failed (server error {resp.status_code}). Please try again.", 'danger')

        except requests.exceptions.ConnectionError:
            flash("Cannot reach the server. Please check your network connection.", 'danger')
        except requests.exceptions.Timeout:
            flash("The server took too long to respond. Please try again.", 'danger')
        except Exception as e:
            flash(f"Unexpected error: {str(e)}", 'danger')

        return render_template('register.html', form_data=request.form.to_dict())

    return render_template('register.html', form_data={})


# ─── Login ────────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
@auth_bp.route('/', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('chat.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash("Please enter both username and password.", "danger")
            return render_template('login.html')

        # ── Step 1: Authenticate with external API ─────────────────────────────
        try:
            token_resp = requests.post(
                API_LOGIN,
                data={'username': username, 'password': password},   # OAuth2 form-urlencoded
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
                timeout=API_TIMEOUT
            )
        except requests.exceptions.ConnectionError:
            flash("Cannot reach the authentication server. Please check your network.", 'danger')
            return render_template('login.html')
        except requests.exceptions.Timeout:
            flash("The server took too long to respond. Please try again.", 'danger')
            return render_template('login.html')
        except Exception as e:
            flash(f"Network error: {str(e)}", 'danger')
            return render_template('login.html')

        if token_resp.status_code != 200:
            flash("Invalid username or password.", "danger")
            return render_template('login.html')

        token_data = token_resp.json()
        access_token = token_data.get('access_token')

        if not access_token:
            flash("Login failed: no token received. Please try again.", 'danger')
            return render_template('login.html')

        # ── Step 2: Get user info from /users/me ───────────────────────────────
        try:
            me_resp = requests.get(
                API_ME,
                headers={'Authorization': f'Bearer {access_token}'},
                timeout=API_TIMEOUT
            )
            me_data = me_resp.json() if me_resp.status_code == 200 else {}
        except Exception:
            me_data = {}

        api_username = me_data.get('username', username)
        api_user_id  = me_data.get('id')           # external API user ID
        api_fullname = me_data.get('fullname', api_username)
        api_age      = me_data.get('age')
        api_gender   = me_data.get('gender')

        # ── Step 3: Ensure local shadow user exists for chat/history/reports ───
        local_user = get_or_create_local_user(
            api_username,
            full_name=api_fullname,
            age=api_age,
            gender=api_gender
        )
        if not local_user:
            flash("Login failed: could not create local user profile. Please try again.", 'danger')
            return render_template('login.html')

        # ── Step 4: Create Flask session ───────────────────────────────────────
        session.clear()
        session['user_id']      = local_user['id']          # local DB id (for chat/history)
        session['api_user_id']  = api_user_id               # external API id
        session['username']     = api_username
        session['full_name']    = local_user.get('full_name') or api_username
        session['language']     = local_user.get('language') or 'en'
        session['access_token'] = access_token              # JWT for future API calls
        session.permanent = True

        return redirect(url_for('chat.index'))

    return render_template('login.html')


# ─── Logout ───────────────────────────────────────────────────────────────────

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))


# ─── API: Set Language ────────────────────────────────────────────────────────

@auth_bp.route('/api/set-language', methods=['POST'])
@login_required
def set_language():
    data = request.get_json(silent=True) or {}
    lang = data.get('language', 'en')
    if lang not in ('en', 'ta'):
        return jsonify({'error': 'Invalid language'}), 400
    session['language'] = lang
    update_user_language(session['user_id'], lang)
    return jsonify({'success': True, 'language': lang})
