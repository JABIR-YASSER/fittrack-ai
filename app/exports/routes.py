"""
CSV + PDF Export Routes
=======================
GET /exports/csv  — Download all workouts as CSV
GET /exports/pdf  — Download full PDF fitness report
"""
import csv
import io
from datetime import datetime
from flask import Response, render_template, current_app
from flask_login import login_required, current_user
from app.exports import exports
from app.models import Workout
from sqlalchemy import func


# ── CSV Export ─────────────────────────────────────────────────────────────

@exports.route('/csv')
@login_required
def export_csv():
    workouts = current_user.workouts.order_by(Workout.date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow(['Date', 'Exercise', 'Category', 'Muscle Group',
                     'Sets', 'Reps', 'Weight (kg)', 'Duration (min)',
                     'Calories', 'Volume', 'Notes'])
    # Rows
    for w in workouts:
        writer.writerow([
            w.date, w.exercise, w.category, w.muscle_group or '',
            w.sets or '', w.reps or '', w.weight_kg or '',
            w.duration_min or '', w.calories, w.volume, w.notes or ''
        ])

    output.seek(0)
    filename = f"fittrack_{current_user.username}_{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


# ── PDF Export ─────────────────────────────────────────────────────────────

@exports.route('/pdf')
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    PURPLE = colors.HexColor('#6366f1')
    DARK   = colors.HexColor('#0a0a0f')
    GRAY   = colors.HexColor('#94a3b8')
    GREEN  = colors.HexColor('#00f5a0')

    style_title = ParagraphStyle('Title', parent=styles['Title'],
                                  textColor=PURPLE, fontSize=24,
                                  spaceAfter=4, alignment=TA_CENTER)
    style_sub   = ParagraphStyle('Sub', parent=styles['Normal'],
                                  textColor=GRAY, fontSize=10,
                                  spaceAfter=16, alignment=TA_CENTER)
    style_h2    = ParagraphStyle('H2', parent=styles['Heading2'],
                                  textColor=PURPLE, fontSize=14, spaceAfter=8)
    style_body  = ParagraphStyle('Body', parent=styles['Normal'],
                                  textColor=colors.black, fontSize=10)

    story = []

    # ── Header ──
    story.append(Paragraph('⚡ FitTrack AI', style_title))
    story.append(Paragraph(
        f'Fitness Report — {current_user.username} — Generated {datetime.now().strftime("%d %B %Y")}',
        style_sub))
    story.append(HRFlowable(width='100%', color=PURPLE, thickness=2))
    story.append(Spacer(1, 0.5*cm))

    # ── User Info ──
    story.append(Paragraph('👤 User Profile', style_h2))
    user_data = [
        ['Username', current_user.username],
        ['Email', current_user.email],
        ['Goal', (current_user.goal or 'N/A').replace('_', ' ').title()],
        ['Level', (current_user.fitness_level or 'N/A').title()],
        ['BMI', f'{current_user.bmi} ({current_user.bmi_category})' if current_user.bmi else 'N/A'],
        ['Member since', current_user.created_at.strftime('%d %B %Y')],
    ]
    t = Table(user_data, colWidths=[5*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
        ('TEXTCOLOR',  (0, 0), (0, -1), PURPLE),
        ('FONTNAME',   (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE',   (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # ── Summary Stats ──
    story.append(HRFlowable(width='100%', color=colors.HexColor('#e2e8f0')))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph('📊 Summary Statistics', style_h2))

    total_w = current_user.workouts.count()
    total_cal = int(current_user.workouts.with_entities(
        func.sum(Workout.calories)).scalar() or 0)

    # Category breakdown
    cats = current_user.workouts.with_entities(
        Workout.category, func.count(Workout.id)
    ).group_by(Workout.category).all()

    stat_data = [
        ['Metric', 'Value'],
        ['Total Workouts', str(total_w)],
        ['Total Calories Burned', f'{total_cal:,} kcal'],
        ['Average Calories / Session',
         f'{int(total_cal/total_w):,} kcal' if total_w else 'N/A'],
    ] + [[f'{cat.title()} Sessions', str(cnt)] for cat, cnt in cats]

    t2 = Table(stat_data, colWidths=[8*cm, 7*cm])
    t2.setStyle(TableStyle([
        ('BACKGROUND',   (0, 0), (-1, 0), PURPLE),
        ('TEXTCOLOR',    (0, 0), (-1, 0), colors.white),
        ('FONTNAME',     (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
    ]))
    story.append(t2)
    story.append(Spacer(1, 0.5*cm))

    # ── Workout History ──
    story.append(HRFlowable(width='100%', color=colors.HexColor('#e2e8f0')))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph('🏋️ Workout History', style_h2))

    workouts = current_user.workouts.order_by(Workout.date.desc()).limit(50).all()

    if workouts:
        headers = ['Date', 'Exercise', 'Category', 'Sets', 'Reps', 'Weight', 'Kcal']
        rows = [headers]
        for w in workouts:
            rows.append([
                w.date.strftime('%Y-%m-%d'),
                w.exercise[:25],
                w.category.title(),
                str(w.sets or '—'),
                str(w.reps or '—'),
                f'{w.weight_kg} kg' if w.weight_kg else '—',
                str(w.calories),
            ])
        col_widths = [2.5*cm, 4.5*cm, 2.5*cm, 1.5*cm, 1.5*cm, 2*cm, 2*cm]
        t3 = Table(rows, colWidths=col_widths, repeatRows=1)
        t3.setStyle(TableStyle([
            ('BACKGROUND',   (0, 0), (-1, 0), PURPLE),
            ('TEXTCOLOR',    (0, 0), (-1, 0), colors.white),
            ('FONTNAME',     (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',     (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 4),
            ('ALIGN', (3, 0), (-1, -1), 'CENTER'),
        ]))
        story.append(t3)
    else:
        story.append(Paragraph('No workouts recorded yet.', style_body))

    # ── Personal Records ──
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', color=colors.HexColor('#e2e8f0')))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph('🏆 Personal Records', style_h2))

    prs = _get_personal_records(current_user)
    if prs:
        pr_data = [['Exercise', 'Best Weight', 'Best Volume', 'Best Session']]
        for pr in prs[:10]:
            pr_data.append([
                pr['exercise'],
                f"{pr['best_weight']} kg" if pr['best_weight'] else '—',
                f"{pr['best_volume']:.0f}" if pr['best_volume'] else '—',
                pr['best_date'].strftime('%Y-%m-%d') if pr['best_date'] else '—',
            ])
        t4 = Table(pr_data, colWidths=[5*cm, 3.5*cm, 3.5*cm, 4.5*cm])
        t4.setStyle(TableStyle([
            ('BACKGROUND',   (0, 0), (-1, 0), colors.HexColor('#10b981')),
            ('TEXTCOLOR',    (0, 0), (-1, 0), colors.white),
            ('FONTNAME',     (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',     (0, 0), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0fdf4')]),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#d1fae5')),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(t4)

    # ── Footer ──
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width='100%', color=PURPLE, thickness=1))
    story.append(Paragraph(
        f'Generated by FitTrack AI • {datetime.now().strftime("%d/%m/%Y %H:%M")}',
        ParagraphStyle('footer', parent=styles['Normal'],
                       textColor=GRAY, fontSize=8, alignment=TA_CENTER)
    ))

    doc.build(story)
    buffer.seek(0)

    filename = f"fittrack_report_{current_user.username}_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(
        buffer.getvalue(),
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


def _get_personal_records(user):
    from collections import defaultdict
    exercise_data = defaultdict(lambda: {'best_weight': 0, 'best_volume': 0, 'best_date': None})
    for w in user.workouts.all():
        ex = w.exercise
        if w.weight_kg and (w.weight_kg > exercise_data[ex]['best_weight']):
            exercise_data[ex]['best_weight'] = w.weight_kg
            exercise_data[ex]['best_date'] = w.date
        if w.volume > exercise_data[ex]['best_volume']:
            exercise_data[ex]['best_volume'] = w.volume
            if not exercise_data[ex]['best_date']:
                exercise_data[ex]['best_date'] = w.date
    return [{'exercise': k, **v} for k, v in exercise_data.items() if v['best_volume'] > 0]
