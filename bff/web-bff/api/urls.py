from django.urls import path
from . import views

urlpatterns = [
    path('health/', views.health_check, name='health'),
    path('home/', views.home_page, name='home'),
    path('startups/', views.list_startups, name='list_startups'),
    path('startups/<int:startup_id>/', views.startup_detail, name='startup_detail'),
    path('startups/<int:startup_id>/reviews/', views.startup_reviews, name='startup_reviews'),
    path('feedbacks/', views.list_feedbacks, name='list_feedbacks'),
    path('feedback/submit/', views.submit_feedback, name='submit_feedback'),
    path('orders/', views.list_orders, name='list_orders'),
    path('availability-templates/', views.availability_templates, name='availability_templates'),

    # Pitching
    path('pitch/submit/', views.submit_pitch_request, name='submit_pitch'),
    path('pitch-requests/add/', views.submit_pitch_request, name='submit_pitch_compat'),
    path('pitch/list/', views.list_pitch_requests, name='list_pitch_requests'),
    path('pitch/<int:request_id>/approve/', views.approve_pitch_request, name='approve_pitch'),
    path('pitch/<int:request_id>/reject/', views.reject_pitch_request, name='reject_pitch'),
    path('slots/', views.list_pitch_slots, name='list_slots'),
    path('slots/<int:slot_id>/book/', views.book_pitch_slot, name='book_slot'),
    # path('availability-templates/', views.list_create_availability_templates, name='availability_templates'),
    path('meetings/', views.list_meetings, name='list_meetings'),
    path('users/login/', views.login, name='login'),
    path('users/register/', views.register, name='register'),
]
