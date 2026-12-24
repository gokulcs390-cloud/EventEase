
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from datetime import date, datetime
import re

from .models import Event, Registration


def event_list(request):
    search_query = request.GET.get('search', '')
    events = Event.objects.all().order_by('event_date')

    if search_query:
        events = events.filter(event_name__icontains=search_query)

    event_data = []

    for event in events:
        registered_count = event.registrations.count()
        available_seats = event.total_seats - registered_count

        event_data.append({
            'event': event,
            'registered_count': registered_count,
            'available_seats': available_seats
        })

    return render(
        request,
        'events/event_list.html',
        {
            'event_data': event_data,
            'search_query': search_query
        }
    )


def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    registered_count = event.registrations.count()
    available_seats = event.total_seats - registered_count

    return render(
        request,
        'events/event_detail.html',
        {
            'event': event,
            'registered_count': registered_count,
            'available_seats': available_seats
        }
    )


def register_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        student_name = request.POST.get('student_name', '').strip()
        student_email = request.POST.get('student_email', '').strip()
        student_phone = request.POST.get('student_phone', '').strip()

        if not re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,149}", student_name):
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Please enter a valid name.'
            })

        try:
            validate_email(student_email)
        except ValidationError:
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Please enter a valid email address.'
            })

        if not re.fullmatch(r'[0-9]{10}', student_phone):
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Phone number must contain exactly 10 digits.'
            })

        existing_registration = Registration.objects.filter(
            event=event,
            student_email=student_email
        ).exists()

        if existing_registration:
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'You have already registered for this event.'
            })

        registered_count = event.registrations.count()
        available_seats = event.total_seats - registered_count

        if available_seats <= 0:
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Sorry! All seats are booked.'
            })

        Registration.objects.create(
            event=event,
            student_name=student_name,
            student_email=student_email,
            student_phone=student_phone
        )

        messages.success(
            request,
            'Registration successful! Thank you for registering.'
        )

        return redirect('event_list')

    return render(request, 'events/register.html', {'event': event})


# Admin Dashboard with Search, Sorting and Chart Data
@staff_member_required
def admin_dashboard(request):
    search_query = request.GET.get('search', '').strip()

    total_events = Event.objects.count()
    total_registrations = Registration.objects.count()

    events = Event.objects.all().order_by('event_date')

    if search_query:
        events = events.filter(
            event_name__icontains=search_query
        )

    event_data = []
    chart_data = []

    for event in events:
        registered_count = event.registrations.count()
        available_seats = event.total_seats - registered_count

        if event.total_seats > 0:
            registration_percentage = round(
                (registered_count / event.total_seats) * 100
            )
        else:
            registration_percentage = 0

        event_data.append({
            'event': event,
            'registered_count': registered_count,
            'available_seats': available_seats,
            'registration_percentage': registration_percentage
        })

        # Simple dictionary containing JSON-compatible values only
        chart_data.append({
            'event_name': event.event_name,
            'registered_count': registered_count,
            'available_seats': available_seats
        })

    # Highest registration percentage first
    event_data.sort(
        key=lambda item: (
            -item['registration_percentage'],
            item['event'].event_date
        )
    )

    # Chart follows the same sorting order
    chart_data.sort(
        key=lambda item: (
            -(
                item['registered_count'] /
                (
                    item['registered_count'] +
                    item['available_seats']
                ) * 100
            ) if (
                item['registered_count'] +
                item['available_seats']
            ) > 0 else 0
        )
    )

    return render(
        request,
        'events/dashboard.html',
        {
            'total_events': total_events,
            'total_registrations': total_registrations,
            'event_data': event_data,
            'chart_data': chart_data,
            'search_query': search_query
        }
    )


# Admin - Add New Event
@staff_member_required
def add_event(request):
    if request.method == 'POST':
        event_name = request.POST.get('event_name', '').strip()
        description = request.POST.get('description', '').strip()
        event_date = request.POST.get('event_date', '').strip()
        event_time = request.POST.get('event_time', '').strip()
        venue = request.POST.get('venue', '').strip()
        total_seats = request.POST.get('total_seats', '').strip()

        if not event_name or not description or not event_date or not event_time or not venue or not total_seats:
            return render(request, 'events/add_event.html', {
                'error': 'Please fill in all fields.'
            })

        if len(event_name) > 200 or len(venue) > 200:
            return render(request, 'events/add_event.html', {
                'error': 'Event name and venue must not exceed 200 characters.'
            })

        try:
            parsed_date = date.fromisoformat(event_date)
            parsed_time = datetime.strptime(event_time, '%H:%M').time()
            parsed_seats = int(total_seats)
        except (ValueError, TypeError):
            return render(request, 'events/add_event.html', {
                'error': 'Please enter a valid date, time and seat count.'
            })

        if parsed_date < date.today():
            return render(request, 'events/add_event.html', {
                'error': 'Event date cannot be in the past.'
            })

        if parsed_seats <= 0:
            return render(request, 'events/add_event.html', {
                'error': 'Total seats must be greater than zero.'
            })

        Event.objects.create(
            event_name=event_name,
            description=description,
            event_date=parsed_date,
            event_time=parsed_time,
            venue=venue,
            total_seats=parsed_seats
        )

        messages.success(request, 'New event added successfully!')
        return redirect('admin_dashboard')

    return render(request, 'events/add_event.html')


# Admin - Edit Existing Event
@staff_member_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        event_name = request.POST.get('event_name', '').strip()
        description = request.POST.get('description', '').strip()
        event_date = request.POST.get('event_date', '').strip()
        event_time = request.POST.get('event_time', '').strip()
        venue = request.POST.get('venue', '').strip()
        total_seats = request.POST.get('total_seats', '').strip()

        if not event_name or not description or not event_date or not event_time or not venue or not total_seats:
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Please fill in all fields.'
            })

        if len(event_name) > 200 or len(venue) > 200:
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Event name and venue must not exceed 200 characters.'
            })

        try:
            parsed_date = date.fromisoformat(event_date)
            parsed_time = datetime.strptime(event_time, '%H:%M').time()
            parsed_seats = int(total_seats)
        except (ValueError, TypeError):
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Please enter a valid date, time and seat count.'
            })

        if parsed_seats <= 0:
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Total seats must be greater than zero.'
            })

        if parsed_seats < event.registrations.count():
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Total seats cannot be less than the number of registered students.'
            })

        event.event_name = event_name
        event.description = description
        event.event_date = parsed_date
        event.event_time = parsed_time
        event.venue = venue
        event.total_seats = parsed_seats
        event.save()

        messages.success(request, 'Event updated successfully!')
        return redirect('admin_dashboard')

    return render(
        request,
        'events/edit_event.html',
        {
            'event': event
        }
    )


# Admin - Delete Event
@staff_member_required
def delete_event(request, event_id):
    if request.method == 'POST':
        event = get_object_or_404(Event, id=event_id)
        event.delete()

        messages.success(
            request,
            'Event and its registrations deleted successfully!'
        )

    return redirect('admin_dashboard')


# Admin - View Student Registrations with Search
@staff_member_required
def event_registrations(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    search_query = request.GET.get('search', '').strip()

    registrations = event.registrations.all().order_by('-registered_at')

    if search_query:
        registrations = registrations.filter(
            student_name__icontains=search_query
        ) | registrations.filter(
            student_email__icontains=search_query
        )

    return render(
        request,
        'events/registrations.html',
        {
            'event': event,
            'registrations': registrations,
            'search_query': search_query
        }
    )


# Admin - Edit Student Registration
@staff_member_required
def edit_registration(request, registration_id):
    registration = get_object_or_404(
        Registration,
        id=registration_id
    )

    if request.method == 'POST':
        student_name = request.POST.get('student_name', '').strip()
        student_email = request.POST.get('student_email', '').strip()
        student_phone = request.POST.get('student_phone', '').strip()

        if not re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,149}", student_name):
            return render(request, 'events/edit_registration.html', {
                'registration': registration,
                'error': 'Please enter a valid name.'
            })

        try:
            validate_email(student_email)
        except ValidationError:
            return render(request, 'events/edit_registration.html', {
                'registration': registration,
                'error': 'Please enter a valid email address.'
            })

        if not re.fullmatch(r'[0-9]{10}', student_phone):
            return render(request, 'events/edit_registration.html', {
                'registration': registration,
                'error': 'Phone number must contain exactly 10 digits.'
            })

        duplicate_email = Registration.objects.filter(
            event=registration.event,
            student_email=student_email
        ).exclude(id=registration.id).exists()

        if duplicate_email:
            return render(request, 'events/edit_registration.html', {
                'registration': registration,
                'error': 'Another student has already used this email.'
            })

        registration.student_name = student_name
        registration.student_email = student_email
        registration.student_phone = student_phone
        registration.save()

        messages.success(
            request,
            'Student registration updated successfully!'
        )

        return redirect(
            'event_registrations',
            event_id=registration.event_id
        )

    return render(
        request,
        'events/edit_registration.html',
        {
            'registration': registration
        }
    )


# Admin - Delete Student Registration
@staff_member_required
def delete_registration(request, registration_id):
    if request.method == 'POST':
        registration = get_object_or_404(
            Registration,
            id=registration_id
        )

        event_id = registration.event_id
        registration.delete()

        messages.success(
            request,
            'Student registration deleted successfully!'
        )

        return redirect(
            'event_registrations',
            event_id=event_id
        )

    return redirect('admin_dashboard')
