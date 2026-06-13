"""
Report Generation Layer (Layer 7)
Generates styled PDF health reports using ReportLab.
"""

import os
import uuid
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'reports')

# ─── Color Palette ────────────────────────────────────────────────────────────
NAVY     = colors.HexColor('#0D1B2A')
BLUE     = colors.HexColor('#1B4F72')
CYAN     = colors.HexColor('#00B4D8')
WHITE    = colors.white
GRAY     = colors.HexColor('#6B7280')
LIGHT    = colors.HexColor('#F0F4F8')
GREEN    = colors.HexColor('#10B981')
YELLOW   = colors.HexColor('#F59E0B')
RED      = colors.HexColor('#EF4444')
DARK     = colors.HexColor('#1F2937')


def _risk_color(risk_level):
    return {'Low': GREEN, 'Moderate': YELLOW, 'High': RED}.get(risk_level, GRAY)


def generate_report(user_info, symptoms, chat_history, prediction, output_dir=None):
    """
    Generate a PDF health report.

    Args:
        user_info: dict with keys: full_name, username, age, gender
        symptoms: list of symptom strings
        chat_history: list of {sender, message, timestamp} dicts
        prediction: dict with disease, confidence, risk_level, precautions
        output_dir: directory to save PDF (defaults to REPORTS_DIR)

    Returns:
        (filename, filepath) tuple
    """
    os.makedirs(output_dir or REPORTS_DIR, exist_ok=True)
    now = datetime.now()
    timestamp_str = now.strftime('%Y%m%d_%H%M%S')
    filename = f"health_report_{user_info.get('username','user')}_{timestamp_str}.pdf"
    filepath = os.path.join(output_dir or REPORTS_DIR, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm,
        title="AI Health Report",
        author="HealthAssist AI"
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        fontSize=22, fontName='Helvetica-Bold',
        textColor=WHITE, alignment=TA_CENTER, spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'SubTitle',
        fontSize=11, fontName='Helvetica',
        textColor=CYAN, alignment=TA_CENTER, spaceAfter=4
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        fontSize=13, fontName='Helvetica-Bold',
        textColor=BLUE, spaceBefore=12, spaceAfter=6,
        borderPad=4
    )
    body_style = ParagraphStyle(
        'Body',
        fontSize=10, fontName='Helvetica',
        textColor=DARK, leading=16, spaceAfter=4
    )
    precaution_style = ParagraphStyle(
        'Precaution',
        fontSize=10, fontName='Helvetica',
        textColor=DARK, leading=16, leftIndent=12, spaceAfter=2
    )

    story = []
    risk_color = _risk_color(prediction.get('risk_level', 'Moderate'))

    # ── Header Banner ─────────────────────────────────────────────────────────
    header_data = [[
        Paragraph("<font color='white' size='20'><b>🏥 AI Health Assistant</b></font>", styles['Normal']),
        Paragraph(f"<font color='#00B4D8' size='9'>Health Report<br/>Generated: {now.strftime('%d %B %Y, %H:%M')}</font>", styles['Normal'])
    ]]
    header_table = Table(header_data, colWidths=[11*cm, 6*cm])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), NAVY),
        ('TEXTCOLOR',  (0,0), (-1,-1), WHITE),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING',(0,0), (-1,-1), 16),
        ('RIGHTPADDING',(0,0),(-1,-1), 16),
        ('TOPPADDING', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING',(0,0),(-1,-1), 14),
        ('ROUNDEDCORNERS', [6]),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.5*cm))

    # ── Patient Information ───────────────────────────────────────────────────
    story.append(Paragraph("Patient Information", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=8))

    patient_data = [
        ["Full Name",  user_info.get('full_name') or user_info.get('username', 'N/A'),
         "Username",   user_info.get('username', 'N/A')],
        ["Age",        str(user_info.get('age', 'N/A')),
         "Gender",     user_info.get('gender', 'N/A').capitalize()],
        ["Report Date", now.strftime('%d %B %Y'),
         "Report Time", now.strftime('%H:%M:%S')],
    ]
    patient_table = Table(patient_data, colWidths=[3.5*cm, 5*cm, 3.5*cm, 5*cm])
    patient_table.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (2,0), (2,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (1,0), (1,-1), 'Helvetica'),
        ('FONTNAME',  (3,0), (3,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0), (-1,-1), 10),
        ('TEXTCOLOR', (0,0), (0,-1), BLUE),
        ('TEXTCOLOR', (2,0), (2,-1), BLUE),
        ('TEXTCOLOR', (1,0), (-1,-1), DARK),
        ('BACKGROUND',(0,0), (-1,-1), LIGHT),
        ('ROWBACKGROUNDS', (0,0), (-1,-1), [LIGHT, WHITE]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D1D5DB')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('VALIGN',  (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(patient_table)
    story.append(Spacer(1, 0.4*cm))

    # ── Symptoms ──────────────────────────────────────────────────────────────
    story.append(Paragraph("Reported Symptoms", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=8))

    symptom_display = [s.replace('_', ' ').title() for s in symptoms]
    if symptom_display:
        # Display in a 3-column grid
        rows = []
        for i in range(0, len(symptom_display), 3):
            row = symptom_display[i:i+3]
            while len(row) < 3:
                row.append('')
            rows.append(row)
        sym_table = Table(rows, colWidths=[5.5*cm, 5.5*cm, 5.5*cm])
        sym_table.setStyle(TableStyle([
            ('FONTNAME',  (0,0), (-1,-1), 'Helvetica'),
            ('FONTSIZE',  (0,0), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (-1,-1), DARK),
            ('BACKGROUND',(0,0), (-1,-1), LIGHT),
            ('ROWBACKGROUNDS', (0,0), (-1,-1), [LIGHT, WHITE]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D1D5DB')),
            ('PADDING', (0,0), (-1,-1), 7),
            ('VALIGN',  (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(sym_table)
    else:
        story.append(Paragraph("No specific symptoms recorded.", body_style))
    story.append(Spacer(1, 0.4*cm))

    # ── Prediction Results ────────────────────────────────────────────────────
    story.append(Paragraph("AI Diagnosis Report", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=8))

    disease = prediction.get('disease', 'Unknown')
    confidence = prediction.get('confidence', 0)
    risk_level = prediction.get('risk_level', 'Unknown')

    result_data = [
        ["Predicted Disease", disease],
        ["Confidence Score", f"{confidence}%"],
        ["Risk Level", risk_level],
    ]
    result_table = Table(result_data, colWidths=[5.5*cm, 11*cm])
    result_table.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (1,0), (1,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0), (-1,-1), 11),
        ('TEXTCOLOR', (0,0), (0,-1), BLUE),
        ('TEXTCOLOR', (1,0), (1,0), DARK),
        ('TEXTCOLOR', (1,1), (1,1), DARK),
        ('TEXTCOLOR', (1,2), (1,2), risk_color),
        ('FONTNAME',  (1,2), (1,2), 'Helvetica-Bold'),
        ('BACKGROUND',(0,0), (-1,-1), LIGHT),
        ('ROWBACKGROUNDS', (0,0), (-1,-1), [LIGHT, WHITE, LIGHT]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D1D5DB')),
        ('PADDING', (0,0), (-1,-1), 10),
        ('VALIGN',  (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(result_table)
    story.append(Spacer(1, 0.4*cm))

    # Risk alert box
    risk_msg = {
        'Low': '✅ Low Risk: Your condition appears manageable. Follow the precautions below.',
        'Moderate': '⚠️ Moderate Risk: Please consult a doctor for proper diagnosis and treatment.',
        'High': '🚨 High Risk: Immediate medical attention is required. Please visit a hospital urgently.'
    }.get(risk_level, '')

    if risk_msg:
        alert_table = Table([[Paragraph(f"<b>{risk_msg}</b>", ParagraphStyle(
            'Alert', fontSize=10, fontName='Helvetica-Bold',
            textColor=WHITE if risk_level == 'High' else DARK
        ))]], colWidths=[16.5*cm])
        alert_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), risk_color),
            ('PADDING', (0,0), (-1,-1), 12),
            ('ROUNDEDCORNERS', [6]),
        ]))
        story.append(alert_table)
        story.append(Spacer(1, 0.4*cm))

    # ── Precautions ───────────────────────────────────────────────────────────
    precautions = prediction.get('precautions', [])
    if precautions:
        story.append(Paragraph("Recommended Precautions", section_style))
        story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=8))
        for i, p in enumerate(precautions, 1):
            story.append(Paragraph(f"<b>{i}.</b> {p}", precaution_style))
        story.append(Spacer(1, 0.4*cm))

    # ── Chat History (last 20 messages) ──────────────────────────────────────
    if chat_history:
        story.append(Paragraph("Consultation Chat History", section_style))
        story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=8))

        recent = chat_history[-20:]
        chat_data = [["Sender", "Message", "Time"]]
        for msg in recent:
            sender = "👤 You" if msg.get('sender') == 'user' else "🤖 Bot"
            text = str(msg.get('message', ''))[:120]
            ts = str(msg.get('timestamp', ''))[:16]
            chat_data.append([sender, text, ts])

        chat_table = Table(chat_data, colWidths=[2.5*cm, 11*cm, 3*cm])
        chat_table.setStyle(TableStyle([
            ('FONTNAME',  (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME',  (0,1), (-1,-1), 'Helvetica'),
            ('FONTSIZE',  (0,0), (-1,-1), 9),
            ('TEXTCOLOR', (0,0), (-1,0), WHITE),
            ('BACKGROUND',(0,0), (-1,0), BLUE),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [LIGHT, WHITE]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D1D5DB')),
            ('PADDING', (0,0), (-1,-1), 6),
            ('VALIGN',  (0,0), (-1,-1), 'TOP'),
            ('WORDWRAP', (1,0), (1,-1), True),
        ]))
        story.append(chat_table)
        story.append(Spacer(1, 0.4*cm))

    # ── Footer Disclaimer ─────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=GRAY, spaceAfter=8))
    disclaimer = (
        "<font size='8' color='grey'>"
        "<b>⚕️ Medical Disclaimer:</b> This report is generated by an AI system for informational purposes only. "
        "It is NOT a substitute for professional medical advice, diagnosis, or treatment. "
        "Always seek the advice of a qualified healthcare professional for any medical condition. "
        "In case of a medical emergency, call your local emergency services immediately."
        "</font>"
    )
    story.append(Paragraph(disclaimer, ParagraphStyle(
        'Disclaimer', fontSize=8, textColor=GRAY, alignment=TA_LEFT, leading=12
    )))

    doc.build(story)
    return filename, filepath
