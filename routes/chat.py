"""
Chat Routes — External API Integration
Handles: Chat messages, prediction display, session management via remote API
"""

import requests
from flask import Blueprint, request, session, jsonify, render_template, redirect, url_for, flash
from routes.auth import login_required, get_current_user
from database.db import (
    save_chat_message, get_chat_history, save_symptoms,
    get_symptoms, save_prediction, get_prediction,
    get_prediction_history, get_all_sessions
)
from api_config import API_CHAT_START, API_CHAT_MESSAGE, API_TIMEOUT

chat_bp = Blueprint('chat', __name__)


# ─── Main Chat Page ───────────────────────────────────────────────────────────

@chat_bp.route('/chat')
@login_required
def index():
    user = get_current_user()
    access_token = session.get('access_token')
    
    sid = session.get('chat_session_id')
    if not sid:
        # Start a remote session
        try:
            resp = requests.post(
                API_CHAT_START,
                headers={'Authorization': f'Bearer {access_token}'},
                timeout=API_TIMEOUT
            )
            if resp.status_code == 200:
                data = resp.json()
                sid = data.get('session_id')
                greeting = data.get('reply')
                session['chat_session_id'] = sid
                
                # Save greeting locally
                history = get_chat_history(user['id'], str(sid))
                if not history and greeting:
                    save_chat_message(user['id'], str(sid), greeting, 'bot')
            else:
                flash("Failed to start health assistant session on external server.", "danger")
                return redirect(url_for('auth.login'))
        except Exception as e:
            flash(f"Connection to the external server failed: {str(e)}", "danger")
            return redirect(url_for('auth.login'))

    history  = get_chat_history(user['id'], str(sid))
    sessions = get_all_sessions(user['id'])
    pred_history = get_prediction_history(user['id'])
    prediction = get_prediction(user['id'], str(sid))
    lang = session.get('language', 'en')

    return render_template('chat.html',
        user=user,
        chat_history=history,
        sessions=sessions,
        prediction_history=pred_history,
        current_prediction=prediction,
        lang=lang,
        session_id=sid
    )


# ─── New Conversation ─────────────────────────────────────────────────────────

@chat_bp.route('/chat/new', methods=['POST'])
@login_required
def new_chat():
    """Start a fresh remote conversation session."""
    user = get_current_user()
    access_token = session.get('access_token')
    session.pop('chat_session_id', None)
    
    try:
        resp = requests.post(
            API_CHAT_START,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=API_TIMEOUT
        )
        if resp.status_code == 200:
            data = resp.json()
            sid = data.get('session_id')
            greeting = data.get('reply')
            session['chat_session_id'] = sid
            # Save greeting to history
            save_chat_message(user['id'], str(sid), greeting, 'bot')
            return jsonify({'success': True, 'session_id': sid, 'greeting': greeting})
        else:
            return jsonify({'error': 'Failed to start a new session on external server.'}), 500
    except Exception as e:
        return jsonify({'error': f'Server connection failed: {str(e)}'}), 500


# ─── Send Message ─────────────────────────────────────────────────────────────

@chat_bp.route('/api/chat', methods=['POST'])
@login_required
def send_message():
    """Process a chat message and return bot response."""
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    message = data.get('message', '').strip()

    if not message:
        return jsonify({'error': 'Empty message'}), 400

    sid = session.get('chat_session_id')
    if not sid:
        return jsonify({'error': 'No active session found.'}), 400

    # Save user message locally
    save_chat_message(user['id'], str(sid), message, 'user')

    # Send to remote backend API
    access_token = session.get('access_token')
    url = API_CHAT_MESSAGE.format(session_id=int(sid))

    try:
        resp = requests.post(
            url,
            json={'message': message},
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=API_TIMEOUT
        )
    except Exception as e:
        return jsonify({'error': f'Failed to connect to backend: {str(e)}'}), 500

    if resp.status_code != 200:
        try:
            err_msg = resp.json().get('detail', 'External server error.')
        except Exception:
            err_msg = 'External server error.'
        return jsonify({'error': f'Backend error: {err_msg}'}), resp.status_code

    res_data = resp.json()
    reply = res_data.get('reply', '')
    symptoms_extracted = res_data.get('symptoms_extracted', [])
    summary = res_data.get('summary')

    # Save bot response locally
    save_chat_message(user['id'], str(sid), reply, 'bot')

    # Save extracted symptoms list
    if symptoms_extracted:
        save_symptoms(user['id'], str(sid), symptoms_extracted, message)

    # Process prediction if summary exists
    prediction_payload = None
    notification = None

    if summary:
        # Parse PossibleConditions
        possible_conditions = summary.get('possible_conditions') or []
        triage_level = (summary.get('triage_level') or 'Low').strip().capitalize()
        
        # Map triage level to low, moderate, high risk level
        if triage_level.lower() == 'emergency' or triage_level.lower() == 'high':
            risk_level = 'High'
        elif triage_level.lower() == 'non-urgent' or triage_level.lower() == 'low':
            risk_level = 'Low'
        else:
            risk_level = 'Moderate'

        # Get primary disease name and confidence
        if possible_conditions:
            disease = possible_conditions[0].get('name', 'Unknown')
            likelihood_str = possible_conditions[0].get('likelihood', '')
            
            # Parse likelihood percentage or keyword
            import re
            pct_match = re.search(r'(\d+)\s*%', likelihood_str)
            if pct_match:
                confidence = float(pct_match.group(1))
            else:
                try:
                    val = float(likelihood_str)
                    if val <= 1.0:
                        confidence = val * 100.0
                    else:
                        confidence = val
                except ValueError:
                    l_lower = likelihood_str.lower()
                    if 'high' in l_lower:
                        confidence = 85.0
                    elif 'mod' in l_lower or 'med' in l_lower:
                        confidence = 50.0
                    else:
                        confidence = 20.0
        else:
            disease = 'Unknown'
            confidence = 50.0

        # Parse precautions
        raw_precautions = summary.get('recommended_next_steps') or ''
        import re
        precautions = [p.strip() for p in re.split(r'[,;\n]+', raw_precautions) if p.strip()]
        if not precautions and raw_precautions:
            precautions = [raw_precautions.strip()]

        # Map top predictions
        top_predictions = []
        for cond in possible_conditions:
            cond_name = cond.get('name', '')
            cond_like = cond.get('likelihood', '')
            
            # Parse confidence for each other possibility
            c_pct = 50.0
            pct_m = re.search(r'(\d+)\s*%', cond_like)
            if pct_m:
                c_pct = float(pct_m.group(1))
            else:
                try:
                    v = float(cond_like)
                    c_pct = v * 100.0 if v <= 1.0 else v
                except ValueError:
                    ll = cond_like.lower()
                    if 'high' in ll:
                        c_pct = 85.0
                    elif 'mod' in ll or 'med' in ll:
                        c_pct = 50.0
                    else:
                        c_pct = 20.0
            
            top_predictions.append({
                'disease': cond_name,
                'confidence': c_pct
            })

        # Construct risk info for notification payload
        alert_type = risk_level.lower()
        risk_info = {
            'level': risk_level,
            'color': 'success' if risk_level == 'Low' else ('warning' if risk_level == 'Moderate' else 'danger'),
            'icon': '✅' if risk_level == 'Low' else ('⚠️' if risk_level == 'Moderate' else '🚨'),
            'message': f"{risk_level} risk.",
            'alert_type': alert_type
        }

        if risk_level == 'Moderate':
            notification = {
                'type': 'moderate',
                'title': 'Doctor Consultation Recommended',
                'message': 'Please consult a doctor for proper diagnosis and treatment.',
                'color': 'warning'
            }
        elif risk_level == 'High':
            notification = {
                'type': 'high',
                'title': '🚨 Emergency Alert',
                'message': 'Immediate medical attention is required! Please go to the nearest hospital or call emergency services.',
                'color': 'danger'
            }

        prediction_payload = {
            'disease':     disease,
            'confidence':  confidence,
            'risk_level':  risk_level,
            'risk_info':   risk_info,
            'precautions': precautions,
            'top_predictions': top_predictions,
        }

        # Save prediction locally
        save_prediction(
            user_id=user['id'],
            session_id=str(sid),
            disease=disease,
            confidence=confidence,
            risk_level=risk_level,
            symptoms_used=symptoms_extracted,
            precautions=precautions
        )

    return jsonify({
        'response':    reply,
        'prediction':  prediction_payload,
        'notification': notification,
        'symptoms':    symptoms_extracted,
        'predicted':   bool(summary),
        'session_id':  sid
    })


# ─── Load Session ─────────────────────────────────────────────────────────────

@chat_bp.route('/api/session/<session_id>', methods=['GET'])
@login_required
def load_session(session_id):
    """Load a historical chat session."""
    user = get_current_user()
    history   = get_chat_history(user['id'], session_id)
    prediction = get_prediction(user['id'], session_id)

    # Switch active session
    session['chat_session_id'] = session_id
    session['chat_predicted'] = bool(prediction)

    return jsonify({
        'history': history,
        'prediction': dict(prediction) if prediction else None
    })


# ─── Get Prediction History ───────────────────────────────────────────────────

@chat_bp.route('/api/prediction-history', methods=['GET'])
@login_required
def prediction_history():
    user = get_current_user()
    history = get_prediction_history(user['id'])
    return jsonify({'history': history})
