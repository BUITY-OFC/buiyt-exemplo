import uuid

from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from . import dashboard_data as data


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

    if request.method == 'POST':
        email = (request.POST.get('email') or 'gestao@buityoficial.com').strip()
        name = (request.POST.get('name') or email.split('@')[0].title()).strip()
        request.session['auth_user'] = {
            'name': name,
            'email': email,
        }
        return redirect('core:dashboard')

    context = {
        'active_tab': active_tab,
        'notice': None,
        'session_id_short': session_key[:10],
    }
    return render(request, 'core/auth.html', context)


def dashboard_view(request, section='visao-geral'):
    if section not in data.SECTION_META:
        raise Http404('Seção não encontrada')

    session = _ensure_visitor_session(request, count_visit=False)
    session_key = session.session_key or session['visitor_id']
    current_user = session.get('auth_user') or {
        'name': 'Gestão BUITY',
        'email': 'gestao@buityoficial.com',
    }
    search_query = (request.GET.get('q') or '').strip()

    context = {
        'nav_groups': data.NAV_GROUPS,
        'active_section': section,
        'section_meta': data.SECTION_META[section],
        'current_user': current_user,
        'session_id_short': session_key[:10],
        'orders': data.ORDERS,
        'clients': data.CLIENTS,
        'client_accounts': data.CLIENT_ACCOUNTS,
        'projects': data.PROJECTS,
        'contracts': data.CONTRACTS,
        'finance_entries': data.FINANCE_ENTRIES,
        'agenda_items': data.AGENDA_ITEMS,
        'communications': data.COMMUNICATIONS,
        'team_members': data.TEAM_MEMBERS,
        'stats_breakdown': data.STATS_BREAKDOWN,
        'search_query': search_query,
        'search_results': data.search_records(search_query) if section == 'pesquisa' else None,
    }
    return render(request, 'core/dashboard.html', context)


def logout_view(request):
    request.session.pop('auth_user', None)
    return redirect('core:auth')


def health(request):
    return JsonResponse({'status': 'ok'})
