
from django.contrib import admin
from .models import Event, Registration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        'event_name',
        'event_date',
        'event_time',
        'venue',
        'total_seats',
    )

    search_fields = ('event_name', 'venue')
    list_filter = ('event_date',)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        'student_name',
        'student_email',
        'student_phone',
        'event',
        'registered_at',
    )

    search_fields = (
        'student_name',
        'student_email',
    )

    list_filter = ('event',)
