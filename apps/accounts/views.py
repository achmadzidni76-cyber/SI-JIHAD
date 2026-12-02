from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from apps.accounts.models import User, AuditLog, LoginHistory
from apps.accounts.decorators import admin_required, log_audit, get_client_ip
from config.storage import process_uploaded_image

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        ip = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not user.is_active:
                LoginHistory.objects.create(
                    user=user,
                    username_attempted=username,
                    ip_address=ip,
                    user_agent=user_agent,
                    status='FAILED'
                )
                messages.error(request, "Akun Anda dinonaktifkan oleh Administrator. Hubungi pihak pesantren.")
                return render(request, 'accounts/login.html')

            login(request, user)
            LoginHistory.objects.create(
                user=user,
                username_attempted=username,
                ip_address=ip,
                user_agent=user_agent,
                status='SUCCESS'
            )
            log_audit(user, 'LOGIN', 'User', user.id, f"Pengguna {user.username} berhasil login ke sistem", request)
            messages.success(request, f"Ahlan wa Sahlan, {user.first_name or user.username}! Anda masuk sebagai {user.get_role_display()}.")
            return redirect('dashboard_redirect')
        else:
            # Check if user exists but wrong password
            existing_user = User.objects.filter(username=username).first()
            LoginHistory.objects.create(
                user=existing_user,
                username_attempted=username,
                ip_address=ip,
                user_agent=user_agent,
                status='FAILED'
            )
            messages.error(request, "Username atau kata sandi yang Anda masukkan salah. Silakan coba lagi.")

    return render(request, 'accounts/login.html')


@login_required
def logout_view(request):
    user = request.user
    log_audit(user, 'LOGOUT', 'User', user.id, f"Pengguna {user.username} logout dari sistem", request)
    logout(request)
    messages.info(request, "Anda telah berhasil keluar dari sistem SI JIHAD.")
    return redirect('landing_home')


@login_required
def dashboard_redirect(request):
    role = getattr(request.user, 'role', 'ADMIN')
    if request.user.is_superuser or role == 'ADMIN':
        return redirect('admin_dashboard')
    elif role == 'PENGURUS':
        return redirect('pengurus_dashboard')
    elif role == 'SANTRI':
        return redirect('santri_dashboard')
    elif role == 'ORANG_TUA':
        return redirect('orang_tua_dashboard')
    return redirect('landing_home')


@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        remove_avatar = request.POST.get('remove_avatar') == '1'

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone_number = phone_number

        old_avatar_name = user.avatar.name if user.avatar else ''

        if 'avatar' in request.FILES:
            try:
                processed_avatar = process_uploaded_image(
                    request.FILES['avatar'],
                    prefix=f"user_{user.id}",
                    max_size=(512, 512),
                    square=True,
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('profile')

            user.avatar = processed_avatar
            user.save()
            if old_avatar_name and old_avatar_name != user.avatar.name:
                user.avatar.storage.delete(old_avatar_name)
        elif remove_avatar and old_avatar_name:
            user.avatar.storage.delete(old_avatar_name)
            user.avatar = None
            user.save()
        else:
            user.save()

        log_audit(user, 'UPDATE_PROFILE', 'User', user.id, "Memperbarui data profil pengguna", request)
        messages.success(request, "Profil Anda berhasil diperbarui.")
        return redirect('profile')

    return render(request, 'accounts/profile.html', {'user_obj': user})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not request.user.check_password(old_password):
            messages.error(request, "Kata sandi lama yang Anda masukkan tidak sesuai.")
            return render(request, 'accounts/change_password.html')

        if len(new_password) < 6:
            messages.error(request, "Kata sandi baru minimal harus 6 karakter.")
            return render(request, 'accounts/change_password.html')

        if new_password != confirm_password:
            messages.error(request, "Konfirmasi kata sandi baru tidak cocok.")
            return render(request, 'accounts/change_password.html')

        request.user.set_password(new_password)
        request.user.must_change_password = False
        request.user.save()
        update_session_auth_hash(request, request.user)
        log_audit(request.user, 'CHANGE_PASSWORD', 'User', request.user.id, "Mengubah kata sandi akun", request)
        messages.success(request, "Kata sandi berhasil diperbarui dengan aman.")
        return redirect('profile')

    return render(request, 'accounts/change_password.html')


@admin_required
def manage_users_view(request):
    search_query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')

    users_list = User.objects.all().order_by('-date_joined')

    if search_query:
        users_list = users_list.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )

    if role_filter:
        users_list = users_list.filter(role=role_filter)

    if status_filter != '':
        is_active = status_filter == '1'
        users_list = users_list.filter(is_active=is_active)

    paginator = Paginator(users_list, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'accounts/manage_users.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'role_choices': User.ROLE_CHOICES,
    })


@admin_required
def toggle_user_status(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, "Anda tidak dapat menonaktifkan akun Anda sendiri.")
        return redirect('manage_users')

    target_user.is_active = not target_user.is_active
    target_user.save()
    status_str = "diaktifkan" if target_user.is_active else "dinonaktifkan"
    log_audit(request.user, 'TOGGLE_USER_STATUS', 'User', target_user.id, f"Status akun {target_user.username} diubah menjadi {status_str}", request)
    messages.success(request, f"Akun {target_user.username} berhasil {status_str}.")
    return redirect('manage_users')


@admin_required
def audit_log_view(request):
    search = request.GET.get('q', '').strip()
    action_filter = request.GET.get('action', '')
    
    logs = AuditLog.objects.select_related('user').all()
    if search:
        logs = logs.filter(
            Q(user__username__icontains=search) |
            Q(model_name__icontains=search) |
            Q(details__icontains=search) |
            Q(ip_address__icontains=search)
        )
    if action_filter:
        logs = logs.filter(action=action_filter)

    paginator = Paginator(logs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'accounts/audit_log.html', {
        'page_obj': page_obj,
        'search': search,
        'action_filter': action_filter,
    })


@admin_required
def login_history_view(request):
    search = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    histories = LoginHistory.objects.select_related('user').all()
    if search:
        histories = histories.filter(
            Q(username_attempted__icontains=search) |
            Q(ip_address__icontains=search)
        )
    if status_filter:
        histories = histories.filter(status=status_filter)

    paginator = Paginator(histories, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'accounts/login_history.html', {
        'page_obj': page_obj,
        'search': search,
        'status_filter': status_filter,
    })
