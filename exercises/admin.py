# exercises/admin.py
from django.contrib import admin
from .models import Exercise


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    """
    Admin interface for Exercise model
    """
    list_display = [
        'exercise_id', 
        'name', 
        'get_muscles_display',
        'get_equipment_display',
        'created_at'
    ]
    
    list_filter = [
        'created_at',
        'updated_at',
    ]
    
    search_fields = [
        'exercise_id',
        'name',
        'target_muscles',
        'equipments',
    ]
    
    readonly_fields = [
        'exercise_id',
        'created_at',
        'updated_at',
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('exercise_id', 'name', 'gif_url')
        }),
        ('Exercise Details', {
            'fields': (
                'target_muscles',
                'body_parts',
                'equipments',
                'secondary_muscles',
            )
        }),
        ('Instructions', {
            'fields': ('instructions',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_muscles_display(self, obj):
        """Display target muscles as comma-separated string"""
        return ', '.join(obj.target_muscles[:3]) if obj.target_muscles else '-'
    get_muscles_display.short_description = 'Target Muscles'
    
    def get_equipment_display(self, obj):
        """Display equipment as comma-separated string"""
        return ', '.join(obj.equipments[:2]) if obj.equipments else '-'
    get_equipment_display.short_description = 'Equipment'
    
    # Pagination
    list_per_page = 50
    
    # Action to export selected exercises
    actions = ['export_as_json']
    
    def export_as_json(self, request, queryset):
        """Export selected exercises as JSON"""
        import json
        from django.http import HttpResponse
        
        data = []
        for exercise in queryset:
            data.append({
                'exerciseId': exercise.exercise_id,
                'name': exercise.name,
                'gifUrl': exercise.gif_url,
                'targetMuscles': exercise.target_muscles,
                'bodyParts': exercise.body_parts,
                'equipments': exercise.equipments,
                'secondaryMuscles': exercise.secondary_muscles,
                'instructions': exercise.instructions,
            })
        
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename="exercises.json"'
        return response
    
    export_as_json.short_description = 'Export selected as JSON'