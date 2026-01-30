# exercises/models.py
from django.db import models
from django.contrib.auth.models import User


class Exercise(models.Model):
    """
    Model untuk menyimpan data exercise dari API
    """
    exercise_id = models.CharField(
        max_length=20, 
        unique=True, 
        primary_key=True,
        verbose_name="Exercise ID"
    )
    name = models.CharField(max_length=200, verbose_name="Exercise Name")
    gif_url = models.URLField(max_length=500, verbose_name="GIF URL")
    
    # JSONField untuk array data
    target_muscles = models.JSONField(default=list, verbose_name="Target Muscles")
    body_parts = models.JSONField(default=list, verbose_name="Body Parts")
    equipments = models.JSONField(default=list, verbose_name="Equipment")
    secondary_muscles = models.JSONField(default=list, blank=True, verbose_name="Secondary Muscles")
    instructions = models.JSONField(default=list, blank=True, verbose_name="Instructions")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'exercises'
        ordering = ['name']
        verbose_name = 'Exercise'
        verbose_name_plural = 'Exercises'
        indexes = [
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return self.name
    
    def get_primary_muscle(self):
        """Return first target muscle"""
        return self.target_muscles[0] if self.target_muscles else "Unknown"
    
    def get_primary_equipment(self):
        """Return first equipment"""
        return self.equipments[0] if self.equipments else "bodyweight"


class Bookmark(models.Model):
    """
    Model untuk menyimpan bookmark exercise per user
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookmarks',
        verbose_name="User"
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.CASCADE,
        related_name='bookmarked_by',
        verbose_name="Exercise"
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Personal Notes",
        help_text="Add your personal notes about this exercise"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'bookmarks'
        unique_together = ('user', 'exercise')
        ordering = ['-created_at']
        verbose_name = 'Bookmark'
        verbose_name_plural = 'Bookmarks'
    
    def __str__(self):
        return f"{self.user.username} - {self.exercise.name}"


class WorkoutPlan(models.Model):
    """
    Model untuk menyimpan workout plan custom user
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workout_plans',
        verbose_name="User"
    )
    name = models.CharField(max_length=200, verbose_name="Plan Name")
    description = models.TextField(blank=True, null=True)
    exercises = models.ManyToManyField(
        Exercise,
        through='WorkoutPlanExercise',
        related_name='workout_plans'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'workout_plans'
        ordering = ['-created_at']
        verbose_name = 'Workout Plan'
        verbose_name_plural = 'Workout Plans'
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"


class WorkoutPlanExercise(models.Model):
    """
    Through model untuk workout plan dengan sets/reps
    """
    workout_plan = models.ForeignKey(
        WorkoutPlan,
        on_delete=models.CASCADE
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.CASCADE
    )
    order = models.PositiveIntegerField(default=0)
    sets = models.PositiveIntegerField(default=3)
    reps = models.PositiveIntegerField(default=10)
    rest_seconds = models.PositiveIntegerField(default=60)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'workout_plan_exercises'
        ordering = ['order']
        unique_together = ('workout_plan', 'exercise')
    
    def __str__(self):
        return f"{self.workout_plan.name} - {self.exercise.name}"

class TrainingPlan(models.Model):
    """
    Model untuk menyimpan training plan 7 hari
    """
    DAYS_OF_WEEK = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='training_plans',
        verbose_name="User"
    )
    name = models.CharField(
        max_length=200, 
        verbose_name="Plan Name",
        default="My Training Plan"
    )
    description = models.TextField(
        blank=True, 
        null=True,
        verbose_name="Description"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'training_plans'
        ordering = ['-created_at']
        verbose_name = 'Training Plan'
        verbose_name_plural = 'Training Plans'
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"


class TrainingDay(models.Model):
    """
    Model untuk menyimpan detail setiap hari dalam training plan
    """
    DAYS_OF_WEEK = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]
    
    training_plan = models.ForeignKey(
        TrainingPlan,
        on_delete=models.CASCADE,
        related_name='training_days'
    )
    day = models.CharField(
        max_length=20,
        choices=DAYS_OF_WEEK,
        verbose_name="Day of Week"
    )
    is_rest_day = models.BooleanField(
        default=False,
        verbose_name="Rest Day"
    )
    target_muscles = models.JSONField(
        default=list,
        verbose_name="Target Muscles",
        help_text="List of muscles to train (e.g., ['chest', 'biceps'])"
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Notes"
    )
    
    class Meta:
        db_table = 'training_days'
        unique_together = ('training_plan', 'day')
        ordering = ['training_plan', 'day']
        verbose_name = 'Training Day'
        verbose_name_plural = 'Training Days'
    
    def __str__(self):
        return f"{self.training_plan.name} - {self.get_day_display()}"
    
    def get_day_order(self):
        """Return numeric order for sorting"""
        days_order = {
            'monday': 1, 'tuesday': 2, 'wednesday': 3, 'thursday': 4,
            'friday': 5, 'saturday': 6, 'sunday': 7
        }
        return days_order.get(self.day, 0)


class TrainingDayExercise(models.Model):
    """
    Model untuk exercise yang di-assign ke specific training day
    """
    training_day = models.ForeignKey(
        TrainingDay,
        on_delete=models.CASCADE,
        related_name='exercises'
    )
    exercise = models.ForeignKey(
        'Exercise',
        on_delete=models.CASCADE
    )
    order = models.PositiveIntegerField(
        default=0,
        verbose_name="Exercise Order"
    )
    sets = models.PositiveIntegerField(
        default=3,
        verbose_name="Sets"
    )
    reps = models.PositiveIntegerField(
        default=10,
        verbose_name="Reps"
    )
    rest_seconds = models.PositiveIntegerField(
        default=60,
        verbose_name="Rest (seconds)"
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Exercise Notes"
    )
    
    class Meta:
        db_table = 'training_day_exercises'
        ordering = ['order']
        verbose_name = 'Training Day Exercise'
        verbose_name_plural = 'Training Day Exercises'
    
    def __str__(self):
        return f"{self.training_day} - {self.exercise.name}"
