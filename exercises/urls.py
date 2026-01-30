# exercises/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path('', views.search_page, name='search_page'),
    path('exercises/', views.exercise_list, name='exercise_list'),
    path('exercises/<str:exercise_id>/', views.exercise_detail, name='exercise_detail'),
    
    # Bookmark endpoints
    path('bookmark/toggle/<str:exercise_id>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('bookmark/update/<str:exercise_id>/', views.update_bookmark_notes, name='update_bookmark_notes'),
    path('bookmark/delete/<str:exercise_id>/', views.delete_bookmark, name='delete_bookmark'),
    path('bookmarks/', views.bookmarks_list, name='bookmarks_list'),

    # Training Plan URLs
    path('plans/', views.my_training_plans, name='my_training_plans'),
    path('plans/create/', views.create_training_plan, name='create_training_plan'),
    path('plans/generate/', views.generate_training_plan, name='generate_training_plan'),
    path('plans/<int:plan_id>/', views.view_training_plan, name='view_training_plan'),
    path('plans/<int:plan_id>/delete/', views.delete_training_plan, name='delete_training_plan'),
    path('plans/<int:plan_id>/export/', views.export_training_plan_pdf, name='export_training_plan_pdf'),
]