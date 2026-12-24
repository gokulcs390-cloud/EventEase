
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import (
    staff_member_required as django_staff_member_required
)
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse
from datetime import date, datetime, time
import re
import csv

from .models import Event, Registration


# Custom Admin Permission Decorator
def staff_member_required(view_func):
    return django_staff_member_required(
        view_func,
        login_url='student_login'
    )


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


# Admin Dashboard
@staff_member_required
def admin_dashboard(request):
    search_query = request.GET.get('search', '').strip()
    date_filter = request.GET.get('date_filter', 'all')
    from_date = request.GET.get('from_date', '').strip()
    to_date = request.GET.get('to_date', '').strip()
    sort_by = request.GET.get('sort_by', 'oldest')

    registration_status = request.GET.get(
        'registration_status', 'all'
    )
    selected_venue = request.GET.get('venue', '').strip()
    time_filter = request.GET.get('time_filter', 'all')
    duration_filter = request.GET.get('duration_filter', 'all')

    date_range_error = ''

    if sort_by not in ['oldest', 'newest']:
        sort_by = 'oldest'

    if registration_status not in ['all', 'full', 'available']:
        registration_status = 'all'

    if time_filter not in ['all', 'morning', 'afternoon', 'evening']:
        time_filter = 'all'

    if duration_filter not in ['all', 'short', 'medium', 'long']:
        duration_filter = 'all'

    today = date.today()

    total_events = Event.objects.count()
    total_registrations = Registration.objects.count()

    total_seats = 0
    booked_seats = 0
    available_seats_total = 0
    full_events = 0

    all_events = Event.objects.all()

    for event in all_events:
        registered_count = event.registrations.count()
        available_seats = event.total_seats - registered_count

        total_seats += event.total_seats
        booked_seats += registered_count
        available_seats_total += max(available_seats, 0)

        if available_seats <= 0:
            full_events += 1

    venues = Event.objects.order_by(
        'venue'
    ).values_list(
        'venue',
        flat=True
    ).distinct()

    events = Event.objects.all()

    if search_query:
        events = events.filter(
            event_name__icontains=search_query
        )

    if selected_venue:
        events = events.filter(venue=selected_venue)

    if date_filter == 'today':
        events = events.filter(event_date=today)
    elif date_filter == 'upcoming':
        events = events.filter(event_date__gt=today)
    elif date_filter == 'past':
        events = events.filter(event_date__lt=today)

    # Custom Date Range Filter
    parsed_from_date = None
    parsed_to_date = None

    if from_date:
        try:
            parsed_from_date = date.fromisoformat(from_date)
        except ValueError:
            date_range_error = 'Please select a valid From Date.'

    if to_date:
        try:
            parsed_to_date = date.fromisoformat(to_date)
        except ValueError:
            date_range_error = 'Please select a valid To Date.'

    if (
        parsed_from_date
        and parsed_to_date
        and parsed_from_date > parsed_to_date
    ):
        date_range_error = 'From Date cannot be later than To Date.'

    if not date_range_error:
        if parsed_from_date:
            events = events.filter(
                event_date__gte=parsed_from_date
            )

        if parsed_to_date:
            events = events.filter(
                event_date__lte=parsed_to_date
            )

    if time_filter == 'morning':
        events = events.filter(event_time__lt=time(12, 0))
    elif time_filter == 'afternoon':
        events = events.filter(
            event_time__gte=time(12, 0),
            event_time__lt=time(18, 0)
        )
    elif time_filter == 'evening':
        events = events.filter(event_time__gte=time(18, 0))

    event_data = []
    chart_data = []

    for event in events:
        start_datetime = datetime.combine(date.today(), event.event_time)
        end_datetime = datetime.combine(date.today(), event.end_time)

        duration_hours = (
            end_datetime - start_datetime
        ).total_seconds() / 3600

        if duration_filter == 'short' and duration_hours >= 2:
            continue
        elif duration_filter == 'medium' and not (
            2 <= duration_hours <= 4
        ):
            continue
        elif duration_filter == 'long' and duration_hours <= 4:
            continue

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
            'registration_percentage': registration_percentage,
            'duration_hours': round(duration_hours, 2)
        })

        chart_data.append({
            'event_name': event.event_name,
            'registered_count': registered_count,
            'available_seats': available_seats
        })

    if registration_status == 'full':
        event_data = [
            item for item in event_data
            if item['available_seats'] <= 0
        ]

        chart_data = [
            item for item in chart_data
            if item['available_seats'] <= 0
        ]

    elif registration_status == 'available':
        event_data = [
            item for item in event_data
            if item['available_seats'] > 0
        ]

        chart_data = [
            item for item in chart_data
            if item['available_seats'] > 0
        ]

    event_data.sort(
        key=lambda item: item['event'].event_date,
        reverse=(sort_by == 'newest')
    )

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

    paginator = Paginator(event_data, 5)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'events/dashboard.html',
        {
            'total_events': total_events,
            'total_registrations': total_registrations,
            'total_seats': total_seats,
            'booked_seats': booked_seats,
            'available_seats_total': available_seats_total,
            'full_events': full_events,
            'event_data': page_obj,
            'page_obj': page_obj,
            'chart_data': chart_data,
            'search_query': search_query,
            'date_filter': date_filter,
            'from_date': from_date,
            'to_date': to_date,
            'date_range_error': date_range_error,
            'sort_by': sort_by,
            'registration_status': registration_status,
            'venues': venues,
            'selected_venue': selected_venue,
            'time_filter': time_filter,
            'duration_filter': duration_filter
        }
    )


# Admin - Export Student Registrations to CSV
@staff_member_required
def export_registrations_csv(request):
    response = HttpResponse(content_type='text/csv')

    response['Content-Disposition'] = (
        'attachment; filename="eventease_registrations.csv"'
    )

    response.write('\ufeff')
    writer = csv.writer(response)

    writer.writerow([
        'Event Name',
        'Student Name',
        'Student Email',
        'Student Phone',
        'Registration Date'
    ])

    registrations = Registration.objects.select_related(
        'event'
    ).order_by('event__event_name', 'student_name')

    for registration in registrations:
        writer.writerow([
            registration.event.event_name,
            registration.student_name,
            registration.student_email,
            registration.student_phone,
            registration.registered_at.strftime('%d-%m-%Y %H:%M')
        ])

    return response


# Admin - Export Event Details to CSV
@staff_member_required
def export_events_csv(request):
    response = HttpResponse(content_type='text/csv')

    response['Content-Disposition'] = (
        'attachment; filename="eventease_events.csv"'
    )

    response.write('\ufeff')
    writer = csv.writer(response)

    writer.writerow([
        'Event Name',
        'Description',
        'Event Date',
        'Start Time',
        'End Time',
        'Duration (Hours)',
        'Venue',
        'Total Seats',
        'Registered Seats',
        'Available Seats',
        'Status'
    ])

    events = Event.objects.all().order_by('event_date')

    for event in events:
        registered_count = event.registrations.count()
        available_seats = max(
            event.total_seats - registered_count,
            0
        )

        start_datetime = datetime.combine(date.today(), event.event_time)
        end_datetime = datetime.combine(date.today(), event.end_time)

        duration_hours = (
            end_datetime - start_datetime
        ).total_seconds() / 3600

        status = 'Full' if available_seats == 0 else 'Available'

        writer.writerow([
            event.event_name,
            event.description,
            event.event_date.strftime('%d-%m-%Y'),
            event.event_time.strftime('%I:%M %p'),
            event.end_time.strftime('%I:%M %p'),
            round(duration_hours, 2),
            event.venue,
            event.total_seats,
            registered_count,
            available_seats,
            status
        ])

    return response


# Admin - Add New Event
@staff_member_required
def add_event(request):
    if request.method == 'POST':
        event_name = request.POST.get('event_name', '').strip()
        description = request.POST.get('description', '').strip()
        event_date = request.POST.get('event_date', '').strip()
        event_time = request.POST.get('event_time', '').strip()
        end_time = request.POST.get('end_time', '').strip()
        venue = request.POST.get('venue', '').strip()
        total_seats = request.POST.get('total_seats', '').strip()

        if (
            not event_name or not description or not event_date
            or not event_time or not end_time or not venue
            or not total_seats
        ):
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
            parsed_end_time = datetime.strptime(end_time, '%H:%M').time()
            parsed_seats = int(total_seats)
        except (ValueError, TypeError):
            return render(request, 'events/add_event.html', {
                'error': 'Please enter a valid date, time and seat count.'
            })

        if parsed_date < date.today():
            return render(request, 'events/add_event.html', {
                'error': 'Event date cannot be in the past.'
            })

        if parsed_end_time <= parsed_time:
            return render(request, 'events/add_event.html', {
                'error': 'End time must be later than start time.'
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
            end_time=parsed_end_time,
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
        end_time = request.POST.get('end_time', '').strip()
        venue = request.POST.get('venue', '').strip()
        total_seats = request.POST.get('total_seats', '').strip()

        if (
            not event_name or not description or not event_date
            or not event_time or not end_time or not venue
            or not total_seats
        ):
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
            parsed_end_time = datetime.strptime(end_time, '%H:%M').time()
            parsed_seats = int(total_seats)
        except (ValueError, TypeError):
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'Please enter a valid date, time and seat count.'
            })

        if parsed_end_time <= parsed_time:
            return render(request, 'events/edit_event.html', {
                'event': event,
                'error': 'End time must be later than start time.'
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
        event.end_time = parsed_end_time
        event.venue = venue
        event.total_seats = parsed_seats
        event.save()

        messages.success(request, 'Event updated successfully!')
        return redirect('admin_dashboard')

    return render(
        request,
        'events/edit_event.html',
        {'event': event}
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
        {'registration': registration}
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
