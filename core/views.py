import uuid

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone


def _ensure_visitor_session(request, count_visit=False):
    if 'visitor_id' not in request.session:
        request.session['visitor_id'] = uuid.uuid4().hex
        request.session['started_at'] = timezone.now().isoformat()

    if count_visit:
        request.session['visits'] = request.session.get('visits', 0) + 1

    if not request.session.session_key:
        request.session.save()

    return request.session


def home(request):
    session = _ensure_visitor_session(request, count_visit=True)
    session_key = session.session_key or session['visitor_id']
    context = {
        'session_id_short': session_key[:10],
        'visit_count': session['visits'],
    }
    return render(request, 'core/home.html', context)


def auth_view(request):
    session = _ensure_visitor_session(request, count_visit=False)
    session_key = session.session_key or session['visitor_id']

    active_tab = request.GET.get('modo', 'login')
    if active_tab not in ('login', 'cadastro'):
        active_tab = 'login'

    notice = None
    if request.method == 'POST':
        action = request.POST.get('action', 'login')
        if action == 'cadastro':
            active_tab = 'cadastro'
            notice = 'Tela de cadastro pronta. O sistema de registro de contas será integrado na próxima etapa.'
        else:
            active_tab = 'login'
            notice = 'Tela de login pronta. O sistema de autenticação será integrado na próxima etapa.'

    context = {
        'active_tab': active_tab,
        'notice': notice,
        'session_id_short': session_key[:10],
    }
    return render(request, 'core/auth.html', context)


def health(request):
    return JsonResponse({'status': 'ok'})
