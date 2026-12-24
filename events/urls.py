
from django.urls import path
from . import views
from . import auth_views

urlpatterns = [
    path('', views.event_list, name='event_list'),

    # Student Authentication
    path('signup/', auth_views.student_signup, name='student_signup'),
    path('login/', auth_views.student_login, name='student_login'),
    path('logout/', auth_views.student_logout, name='student_logout'),

    # Student Dashboard
    path(
        'student/dashboard/',
        auth_views.student_dashboard,
        name='student_dashboard'
    ),

    # Student Profile
    path(
        'student/profile/',
        auth_views.student_profile,
        name='student_profile'
    ),

    # Events
    path('event/<int:event_id>/', views.event_detail, name='event_detail'),
    path(
        'register/<int:event_id>/',
        auth_views.student_register_event,
        name='register_event'
    ),

    # Admin Dashboard
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/export-registrations/', views.export_registrations_csv, name='export_registrations_csv'),
    path('dashboard/export-events/', views.export_events_csv, name='export_events_csv'),
    path('dashboard/event/add/', views.add_event, name='add_event'),
    path('dashboard/event/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('dashboard/event/<int:event_id>/delete/', views.delete_event, name='delete_event'),
    path('dashboard/event/<int:event_id>/registrations/', views.event_registrations, name='event_registrations'),
    path('dashboard/registration/<int:registration_id>/edit/', views.edit_registration, name='edit_registration'),
    path('dashboard/registration/<int:registration_id>/delete/', views.delete_registration, name='delete_registration'),
    path('student/registration/<int:registration_id>/cancel/',auth_views.student_cancel_registration,name='student_cancel_registration'),
]
