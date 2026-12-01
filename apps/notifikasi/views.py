from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from apps.notifikasi.models import Notifikasi


@login_required
def notifikasi_list(request):
    qs = Notifikasi.objects.filter(user=request.user)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'notifikasi/notifikasi_list.html', {'page_obj': page_obj})


@login_required
def notifikasi_mark_read(request, pk):
    notif = get_object_or_404(Notifikasi, pk=pk, user=request.user)
    notif.is_read = True
    notif.save(update_fields=['is_read'])
    if notif.tautan:
        return redirect(notif.tautan)
    return redirect('notifikasi_list')


@login_required
def notifikasi_mark_all_read(request):
    Notifikasi.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'Semua notifikasi ditandai sudah dibaca.')
    return redirect('notifikasi_list')
