"""
Report Routes — External API Integration
Handles: PDF downloading and streaming from remote API
"""

import os
import requests
from flask import Blueprint, session, jsonify, send_file, abort
from routes.auth import login_required, get_current_user
from database.db import save_report, get_reports, get_prediction
from api_config import API_CHAT_REPORT, API_TIMEOUT

report_bp = Blueprint('report', __name__)

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'reports')


@report_bp.route('/api/generate-report', methods=['POST'])
@login_required
def generate():
    """Generate/download the PDF health report for the current session."""
    user = get_current_user()
    sid  = session.get('chat_session_id')

    if not sid:
        return jsonify({'error': 'No active chat session found.'}), 400

    prediction = get_prediction(user['id'], str(sid))
    if not prediction:
        return jsonify({'error': 'No prediction found. Please complete a symptom analysis first.'}), 400

    access_token = session.get('access_token')
    
    try:
        url = API_CHAT_REPORT.format(session_id=int(sid))
    except (ValueError, TypeError):
        return jsonify({'error': 'Report download is only supported for consultations analyzed by the current external AI assistant. Older historical logs cannot be downloaded.'}), 400

    try:
        resp = requests.get(
            url,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=API_TIMEOUT
        )
        if resp.status_code != 200:
            return jsonify({'error': f'Failed to download report from external server (status {resp.status_code})'}), resp.status_code

        os.makedirs(REPORTS_DIR, exist_ok=True)
        filename = f"report_{sid}.pdf"
        filepath = os.path.join(REPORTS_DIR, filename)

        with open(filepath, 'wb') as f:
            f.write(resp.content)

        # Save to DB
        save_report(user['id'], str(sid), filename, filepath)

        return jsonify({
            'success': True,
            'filename': filename,
            'download_url': f'/report/download/{filename}'
        })
    except Exception as e:
        return jsonify({'error': f'Report generation failed: {str(e)}'}), 500


@report_bp.route('/report/download/<filename>')
@login_required
def download(filename):
    """Stream the PDF report to the browser."""
    # Security: only alphanumeric + underscores + dashes + dots
    import re
    if not re.match(r'^[\w\-. ]+\.pdf$', filename):
        abort(400)

    filepath = os.path.join(REPORTS_DIR, filename)
    if not os.path.exists(filepath):
        abort(404)

    return send_file(
        filepath,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )


@report_bp.route('/api/reports', methods=['GET'])
@login_required
def list_reports():
    """List all reports for the current user."""
    user = get_current_user()
    reports = get_reports(user['id'])
    return jsonify({'reports': reports})
