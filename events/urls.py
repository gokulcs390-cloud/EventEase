
from django.urls import path
from . import views

urlpatterns = [
    path('', views.event_list, name='event_list'),

    path(
        'event/<int:event_id>/',
        views.event_detail,
        name='event_detail'
    ),

    path(
        'register/<int:event_id>/',
        views.register_event,
        name='register_event'
    ),

    path(
        'dashboard/',
        views.admin_dashboard,
        name='admin_dashboard'
    ),

    path(
        'dashboard/export-registrations/',
        views.export_registrations_csv,
        name='export_registrations_csv'
    ),

    path(
        'dashboard/export-events/',
        views.export_events_csv,
        name='export_events_csv'
    ),

    path(
        'dashboard/event/add/',
        views.add_event,
        name='add_event'
    ),

    path(
        'dashboard/event/<int:event_id>/edit/',
        views.edit_event,
        name='edit_event'
    ),

    path(
        'dashboard/event/<int:event_id>/delete/',
        views.delete_event,
        name='delete_event'
    ),

    path(
        'dashboard/event/<int:event_id>/registrations/',
        views.event_registrations,
        name='event_registrations'
    ),

    path(
        'dashboard/registration/<int:registration_id>/edit/',
        views.edit_registration,
        name='edit_registration'
    ),

    path(
        'dashboard/registration/<int:registration_id>/delete/',
        views.delete_registration,
        name='delete_registration'
    ),
]
