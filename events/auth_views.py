
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Count, F

from .models import Event, Registration


def get_user_dashboard(user):
    if user.is_staff:
        return 'admin_dashboard'
    return 'student_dashboard'


def student_signup(request):
    if request.user.is_authenticated:
        return redirect(get_user_dashboard(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password or not confirm_password:
            return render(request, 'events/student_signup.html', {
                'error': 'Please fill in all fields.'
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'events/student_signup.html', {
                'error': 'Username already exists.'
            })

        if User.objects.filter(email=email).exists():
            return render(request, 'events/student_signup.html', {
                'error': 'Email already registered.'
            })

        if password != confirm_password:
            return render(request, 'events/student_signup.html', {
                'error': 'Passwords do not match.'
            })

        if len(password) < 8:
            return render(request, 'events/student_signup.html', {
                'error': 'Password must contain at least 8 characters.'
            })

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        login(request, user)
        messages.success(request, 'Account created successfully!')

        return redirect('student_dashboard')

    return render(request, 'events/student_signup.html')


def student_login(request):
    if request.user.is_authenticated:
        return redirect(get_user_dashboard(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            messages.success(request, 'Login successful!')

            return redirect(get_user_dashboard(user))

        return render(request, 'events/student_login.html', {
            'error': 'Invalid username or password.'
        })

    return render(request, 'events/student_login.html')


@login_required
def student_dashboard(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    my_registrations = Registration.objects.filter(
        user=request.user
    ).select_related('event').order_by('-registered_at')

    registered_event_ids = my_registrations.values_list(
        'event_id',
        flat=True
    )

    available_events = Event.objects.filter(
        event_date__gte=timezone.localdate()
    ).annotate(
        registered_count=Count('registrations'),
        available_seats=F('total_seats') - Count('registrations')
    ).order_by('event_date', 'event_time')

    context = {
        'my_registrations': my_registrations,
        'available_events': available_events,
        'registered_event_ids': registered_event_ids,
    }

    return render(request, 'events/student_dashboard.html', context)


@login_required
def student_profile(request):
    user = request.user

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip()

            if not username or not email:
                messages.error(request, 'Please fill in all profile fields.')
                return redirect('student_profile')

            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, 'Please enter a valid email address.')
                return redirect('student_profile')

            if User.objects.filter(username=username).exclude(
                id=user.id
            ).exists():
                messages.error(request, 'Username already exists.')
                return redirect('student_profile')

            if User.objects.filter(email=email).exclude(
                id=user.id
            ).exists():
                messages.error(request, 'Email already registered.')
                return redirect('student_profile')

            user.username = username
            user.email = email
            user.save()

            messages.success(request, 'Profile updated successfully!')
            return redirect('student_profile')

        elif action == 'change_password':
            current_password = request.POST.get('current_password', '')
            new_password = request.POST.get('new_password', '')
            confirm_password = request.POST.get('confirm_password', '')

            if not user.check_password(current_password):
                messages.error(request, 'Current password is incorrect.')
                return redirect('student_profile')

            if len(new_password) < 8:
                messages.error(
                    request,
                    'New password must contain at least 8 characters.'
                )
                return redirect('student_profile')

            if new_password != confirm_password:
                messages.error(request, 'New passwords do not match.')
                return redirect('student_profile')

            user.set_password(new_password)
            user.save()

            update_session_auth_hash(request, user)

            messages.success(request, 'Password changed successfully!')
            return redirect('student_profile')

    return render(request, 'events/student_profile.html')


@login_required
def student_register_event(request, event_id):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        student_name = request.user.username
        student_email = request.user.email
        student_phone = request.POST.get('student_phone', '').strip()

        if not student_email:
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Please add an email address to your account.'
            })

        try:
            validate_email(student_email)
        except ValidationError:
            return render(request, 'events/register.html', {
                'event': event,
                'error': 'Your account email address is invalid.'
            })

        if not student_phone.isdigit() or len(student_phone) != 10:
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
            user=request.user,
            student_name=student_name,
            student_email=student_email,
            student_phone=student_phone
        )

        messages.success(
            request,
            'Event registration successful!'
        )

        return redirect('student_dashboard')

    return render(request, 'events/register.html', {
        'event': event
    })


@login_required
def student_cancel_registration(request, registration_id):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    if request.method == 'POST':
        registration = get_object_or_404(
            Registration,
            id=registration_id,
            user=request.user
        )

        registration.delete()

        messages.success(
            request,
            'Event registration cancelled successfully!'
        )

    return redirect('student_dashboard')


def student_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have logged out successfully.')

    return redirect('event_list')
