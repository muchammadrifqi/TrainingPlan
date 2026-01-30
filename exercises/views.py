# exercises/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from exercises.models import Exercise, Bookmark, WorkoutPlan, TrainingPlan, TrainingDay, TrainingDayExercise
import random
import json


# =========================
# Search Page
# =========================
def search_page(request):
    """
    Display search form with muscles and equipments from database
    """
    all_exercises = Exercise.objects.all()
    
    muscles_set = set()
    equipments_set = set()
    
    for exercise in all_exercises:
        muscles_set.update(exercise.target_muscles)
        equipments_set.update(exercise.equipments)
    
    context = {
        "muscles": sorted(muscles_set),
        "equipments": sorted(equipments_set),
        "total_exercises": all_exercises.count(),
    }
    
    return render(request, "exercises/search.html", context)


# =========================
# Exercise List Page
# =========================
def exercise_list(request):
    """
    Display filtered exercise list based on muscle and/or equipment
    """
    muscle = request.GET.get("muscle", "all").lower()
    equipment = request.GET.get("equipment", "all").lower()

    if muscle == "all" and equipment == "all":
        return redirect("search_page")

    exercises = Exercise.objects.all()

    if muscle != "all":
        exercises = exercises.filter(target_muscles__icontains=muscle)
    
    if equipment != "all":
        exercises = exercises.filter(equipments__icontains=equipment)

    # Get user's bookmarks if authenticated
    bookmarked_ids = []
    if request.user.is_authenticated:
        bookmarked_ids = list(
            Bookmark.objects.filter(user=request.user)
            .values_list('exercise_id', flat=True)
        )

    # Convert to list with bookmark status
    exercises_list = []
    for ex in exercises:
        exercises_list.append({
            'exerciseId': ex.exercise_id,
            'name': ex.name,
            'gifUrl': ex.gif_url,
            'targetMuscles': ex.target_muscles,
            'bodyParts': ex.body_parts,
            'equipments': ex.equipments,
            'secondaryMuscles': ex.secondary_muscles,
            'isBookmarked': ex.exercise_id in bookmarked_ids,
        })

    return render(
        request,
        "exercises/list.html",
        {
            "exercises": exercises_list,
            "muscle": muscle,
            "equipment": equipment,
            "rate_limited": False,
        }
    )


# =========================
# Exercise Detail Page
# =========================
def exercise_detail(request, exercise_id):
    """
    Display detailed information about a specific exercise
    """
    exercise = get_object_or_404(Exercise, exercise_id=exercise_id)
    
    # Check if bookmarked
    is_bookmarked = False
    bookmark = None
    if request.user.is_authenticated:
        try:
            bookmark = Bookmark.objects.get(user=request.user, exercise=exercise)
            is_bookmarked = True
        except Bookmark.DoesNotExist:
            pass
    
    exercise_dict = {
        'exerciseId': exercise.exercise_id,
        'name': exercise.name,
        'gifUrl': exercise.gif_url,
        'targetMuscles': exercise.target_muscles,
        'bodyParts': exercise.body_parts,
        'equipments': exercise.equipments,
        'secondaryMuscles': exercise.secondary_muscles,
        'instructions': exercise.instructions,
        'isBookmarked': is_bookmarked,
        'notes': bookmark.notes if bookmark else '',
    }
    
    return render(
        request,
        "exercises/detail.html",
        {"exercise": exercise_dict}
    )


# =========================
# Bookmark Toggle (AJAX)
# =========================
@login_required
def toggle_bookmark(request, exercise_id):
    """
    Toggle bookmark for an exercise (AJAX endpoint)
    """
    if request.method == 'POST':
        exercise = get_object_or_404(Exercise, exercise_id=exercise_id)
        
        bookmark, created = Bookmark.objects.get_or_create(
            user=request.user,
            exercise=exercise
        )
        
        if not created:
            # Bookmark exists, delete it
            bookmark.delete()
            return JsonResponse({
                'status': 'removed',
                'message': 'Bookmark removed',
                'isBookmarked': False
            })
        else:
            return JsonResponse({
                'status': 'added',
                'message': 'Bookmark added',
                'isBookmarked': True
            })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


# =========================
# Bookmarks List Page
# =========================
@login_required
def bookmarks_list(request):
    """
    Display all bookmarked exercises for current user
    """
    bookmarks = Bookmark.objects.filter(user=request.user).select_related('exercise')
    
    exercises_list = []
    for bookmark in bookmarks:
        ex = bookmark.exercise
        exercises_list.append({
            'exerciseId': ex.exercise_id,
            'name': ex.name,
            'gifUrl': ex.gif_url,
            'targetMuscles': ex.target_muscles,
            'bodyParts': ex.body_parts,
            'equipments': ex.equipments,
            'secondaryMuscles': ex.secondary_muscles,
            'isBookmarked': True,
            'notes': bookmark.notes,
            'bookmarkedAt': bookmark.created_at,
        })
    
    return render(
        request,
        "exercises/bookmarks.html",
        {"exercises": exercises_list}
    )


# =========================
# Update Bookmark Notes
# =========================
@login_required
def update_bookmark_notes(request, exercise_id):
    """
    Update notes for a bookmarked exercise
    """
    if request.method == 'POST':
        exercise = get_object_or_404(Exercise, exercise_id=exercise_id)
        notes = request.POST.get('notes', '')
        
        bookmark, created = Bookmark.objects.get_or_create(
            user=request.user,
            exercise=exercise
        )
        
        bookmark.notes = notes
        bookmark.save()
        
        messages.success(request, 'Notes updated successfully!')
        return redirect('exercise_detail', exercise_id=exercise_id)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


# =========================
# Delete Bookmark
# =========================
@login_required
def delete_bookmark(request, exercise_id):
    """
    Delete a bookmark
    """
    if request.method == 'POST':
        exercise = get_object_or_404(Exercise, exercise_id=exercise_id)
        
        try:
            bookmark = Bookmark.objects.get(user=request.user, exercise=exercise)
            bookmark.delete()
            messages.success(request, 'Bookmark removed!')
        except Bookmark.DoesNotExist:
            messages.warning(request, 'Bookmark not found')
        
        # Redirect back to previous page or bookmarks list
        next_url = request.POST.get('next', 'bookmarks_list')
        return redirect(next_url)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

# =========================
# Training Plan Creation
# =========================
@login_required
def create_training_plan(request):
    """
    Form untuk input training plan 7 hari
    """
    # Get all unique muscles for dropdown
    all_exercises = Exercise.objects.all()
    muscles_set = set()
    for ex in all_exercises:
        muscles_set.update(ex.target_muscles)
    
    context = {
        'muscles': sorted(muscles_set),
        'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    }
    
    return render(request, 'exercises/create_plan.html', context)


@login_required
def generate_training_plan(request):
    """
    Generate training plan berdasarkan input user
    """
    if request.method != 'POST':
        return redirect('create_training_plan')
    
    # Get form data
    plan_name = request.POST.get('plan_name', 'My Training Plan')
    
    # Create training plan
    training_plan = TrainingPlan.objects.create(
        user=request.user,
        name=plan_name
    )
    
    days_order = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    
    for day in days_order:
        is_rest = request.POST.get(f'{day}_rest') == 'on'
        muscles_raw = request.POST.get(f'{day}_muscles', '')
        
        # Parse muscles (comma separated)
        target_muscles = [m.strip().lower() for m in muscles_raw.split(',') if m.strip()]
        
        # Create training day
        training_day = TrainingDay.objects.create(
            training_plan=training_plan,
            day=day,
            is_rest_day=is_rest,
            target_muscles=target_muscles
        )
        
        # Generate exercises if not rest day
        if not is_rest and target_muscles:
            exercises = generate_exercises_for_muscles(target_muscles)
            
            for i, exercise_data in enumerate(exercises):
                TrainingDayExercise.objects.create(
                    training_day=training_day,
                    exercise=exercise_data['exercise'],
                    order=i + 1,
                    sets=exercise_data.get('sets', 3),
                    reps=exercise_data.get('reps', 10),
                    rest_seconds=exercise_data.get('rest', 60)
                )
    
    messages.success(request, f'Training plan "{plan_name}" created successfully!')
    return redirect('view_training_plan', plan_id=training_plan.id)


def generate_exercises_for_muscles(target_muscles, exercises_per_muscle=2):
    """
    Generate random exercises untuk target muscles
    """
    selected_exercises = []
    
    for muscle in target_muscles:
        # Get exercises for this muscle
        exercises = Exercise.objects.filter(
            target_muscles__icontains=muscle
        )
        
        if exercises.exists():
            # Random select exercises
            muscle_exercises = random.sample(
                list(exercises), 
                min(exercises_per_muscle, exercises.count())
            )
            
            for ex in muscle_exercises:
                selected_exercises.append({
                    'exercise': ex,
                    'sets': random.choice([3, 4]),
                    'reps': random.choice([8, 10, 12, 15]),
                    'rest': random.choice([60, 90, 120])
                })
    
    return selected_exercises


@login_required
def view_training_plan(request, plan_id):
    """
    View training plan detail
    """
    training_plan = get_object_or_404(
        TrainingPlan, 
        id=plan_id, 
        user=request.user
    )
    
    # Get all training days with exercises
    training_days = training_plan.training_days.all().prefetch_related('exercises__exercise')
    
    # Sort by day order
    days_data = []
    for training_day in training_days:
        exercises_list = []
        for tde in training_day.exercises.all():
            exercises_list.append({
                'exerciseId': tde.exercise.exercise_id,
                'name': tde.exercise.name,
                'gifUrl': tde.exercise.gif_url,
                'targetMuscles': tde.exercise.target_muscles,
                'equipments': tde.exercise.equipments,
                'sets': tde.sets,
                'reps': tde.reps,
                'rest': tde.rest_seconds,
                'order': tde.order,
            })
        
        days_data.append({
            'day': training_day.get_day_display(),
            'day_key': training_day.day,
            'is_rest': training_day.is_rest_day,
            'target_muscles': training_day.target_muscles,
            'exercises': sorted(exercises_list, key=lambda x: x['order']),
            'day_order': training_day.get_day_order()
        })
    
    # Sort by day order
    days_data.sort(key=lambda x: x['day_order'])
    
    context = {
        'training_plan': training_plan,
        'days_data': days_data
    }
    
    return render(request, 'exercises/view_plan.html', context)


@login_required
def my_training_plans(request):
    """
    List all training plans for current user
    """
    plans = TrainingPlan.objects.filter(user=request.user)
    
    context = {
        'plans': plans
    }
    
    return render(request, 'exercises/my_plans.html', context)


@login_required
def delete_training_plan(request, plan_id):
    """
    Delete training plan
    """
    if request.method == 'POST':
        training_plan = get_object_or_404(
            TrainingPlan, 
            id=plan_id, 
            user=request.user
        )
        
        plan_name = training_plan.name
        training_plan.delete()
        
        messages.success(request, f'Training plan "{plan_name}" deleted successfully!')
        return redirect('my_training_plans')
    
    return redirect('my_training_plans')


# =========================
# PDF Export with Instructions - Side-by-side Layout
# =========================
@login_required
def export_training_plan_pdf(request, plan_id):
    """
    Export training plan as PDF with detailed instructions and side-by-side image layout
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, 
            Spacer, PageBreak, KeepTogether, Image, Frame
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch, cm
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
        from io import BytesIO
        import requests
        from PIL import Image as PILImage
        from io import BytesIO as ImageBuffer
    except ImportError as e:
        messages.error(request, f'Required library not installed: {str(e)}. Run: pip install reportlab Pillow requests')
        return redirect('view_training_plan', plan_id=plan_id)
    
    training_plan = get_object_or_404(
        TrainingPlan, 
        id=plan_id, 
        user=request.user
    )
    
    # Create PDF buffer
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4,
        topMargin=2*cm,
        bottomMargin=2*cm,
        leftMargin=2*cm,
        rightMargin=2*cm
    )
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#1b4332'),
        spaceAfter=10,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#52b788'),
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    day_style = ParagraphStyle(
        'DayTitle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor('#52b788'),
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    exercise_name_style = ParagraphStyle(
        'ExerciseName',
        parent=styles['Heading3'],
        fontSize=13,
        textColor=colors.HexColor('#1b4332'),
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    
    instruction_style = ParagraphStyle(
        'Instruction',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#2d6a4f'),
        alignment=TA_LEFT,
        spaceAfter=3,
        leading=12
    )
    
    spec_style = ParagraphStyle(
        'Specs',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#52b788'),
        fontName='Helvetica-Bold',
        spaceAfter=8
    )
    
    # Header
    elements.append(Paragraph(training_plan.name, title_style))
    elements.append(Paragraph(f"Created: {training_plan.created_at.strftime('%B %d, %Y')}", subtitle_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # Get training days
    training_days = training_plan.training_days.all().prefetch_related('exercises__exercise')
    
    for idx, training_day in enumerate(sorted(training_days, key=lambda x: x.get_day_order())):
        # Day header
        day_elements = []
        
        # Day title
        day_elements.append(Paragraph(f"<b>{training_day.get_day_display().upper()}</b>", day_style))
        
        if training_day.is_rest_day:
            rest_text = Paragraph(
                "<i>Rest Day - Recovery and muscle repair</i>", 
                instruction_style
            )
            day_elements.append(rest_text)
            day_elements.append(Spacer(1, 0.3*inch))
        else:
            # Target muscles
            if training_day.target_muscles:
                muscles_text = f"<b>Target Muscles:</b> {', '.join([m.title() for m in training_day.target_muscles])}"
                day_elements.append(Paragraph(muscles_text, spec_style))
                day_elements.append(Spacer(1, 0.15*inch))
            
            # Exercises with side-by-side layout
            exercises = training_day.exercises.all().order_by('order')
            
            for tde in exercises:
                # Download and prepare image
                img_object = None
                try:
                    response = requests.get(tde.exercise.gif_url, timeout=5)
                    if response.status_code == 200:
                        gif_data = ImageBuffer(response.content)
                        pil_image = PILImage.open(gif_data)
                        
                        # Convert to RGB
                        if pil_image.mode in ('RGBA', 'LA', 'P'):
                            background = PILImage.new('RGB', pil_image.size, (255, 255, 255))
                            if pil_image.mode == 'P':
                                pil_image = pil_image.convert('RGBA')
                            background.paste(pil_image, mask=pil_image.split()[-1] if pil_image.mode == 'RGBA' else None)
                            pil_image = background
                        
                        # Save as JPEG
                        img_buffer = ImageBuffer()
                        pil_image.save(img_buffer, format='JPEG', quality=85)
                        img_buffer.seek(0)
                        
                        # Create ReportLab image
                        img_object = Image(img_buffer, width=2.2*inch, height=2.2*inch)
                except Exception as e:
                    pass
                
                # Build text content
                text_content = []
                
                # Exercise number and name
                exercise_title = f"{tde.order}. {tde.exercise.name.title()}"
                text_content.append(Paragraph(exercise_title, exercise_name_style))
                
                # Exercise specs
                specs_text = f"<b>Sets:</b> {tde.sets} | <b>Reps:</b> {tde.reps} | <b>Rest:</b> {tde.rest_seconds}s"
                text_content.append(Paragraph(specs_text, spec_style))
                
                # Equipment and muscles
                equip_text = f"<b>Equipment:</b> {', '.join([e.title() for e in tde.exercise.equipments])}"
                text_content.append(Paragraph(equip_text, instruction_style))
                
                muscles_text = f"<b>Muscles:</b> {', '.join([m.title() for m in tde.exercise.target_muscles])}"
                text_content.append(Paragraph(muscles_text, instruction_style))
                
                text_content.append(Spacer(1, 0.08*inch))
                
                # Instructions
                if tde.exercise.instructions:
                    text_content.append(Paragraph("<b>How to perform:</b>", instruction_style))
                    
                    for i, instruction in enumerate(tde.exercise.instructions, 1):
                        # Remove "Step:X" prefix
                        clean_instruction = instruction.replace(f'Step:{i}', '').strip()
                        inst_text = f"• {clean_instruction}"
                        text_content.append(Paragraph(inst_text, instruction_style))
                
                # Create side-by-side table layout
                if img_object:
                    # Image on left, text on right
                    table_data = [[img_object, text_content]]
                    
                    exercise_table = Table(
                        table_data,
                        colWidths=[2.5*inch, 4*inch]
                    )
                    
                    exercise_table.setStyle(TableStyle([
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('LEFTPADDING', (0, 0), (0, 0), 0),
                        ('RIGHTPADDING', (1, 0), (1, 0), 0),
                        ('TOPPADDING', (0, 0), (-1, -1), 0),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
                    ]))
                    
                    day_elements.append(exercise_table)
                else:
                    # No image, just text
                    for element in text_content:
                        day_elements.append(element)
                
                day_elements.append(Spacer(1, 0.25*inch))
        
        # Add all day elements
        elements.extend(day_elements)
        
        # Page break after each day (except last)
        if idx < len(training_days) - 1:
            elements.append(PageBreak())
    
    # Footer
    elements.append(Spacer(1, 0.3*inch))
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    elements.append(Paragraph(
        f"Generated by Exercise Finder • {training_plan.created_at.strftime('%B %d, %Y')}", 
        footer_style
    ))
    
    # Build PDF
    doc.build(elements)
    
    # Get PDF value
    pdf = buffer.getvalue()
    buffer.close()
    
    # Create response
    response = HttpResponse(content_type='application/pdf')
    safe_filename = training_plan.name.replace(' ', '_').replace('/', '-')
    response['Content-Disposition'] = f'attachment; filename="{safe_filename}.pdf"'
    response.write(pdf)
    
    return response