import uuid

from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import dashboard_data as data
from .models import ChatMessage, ClientAccount, ClientTask


def _ensure_visitor_session(request, count_visit=False):
    if 'visitor_id' not in request.session:
        request.session['visitor_id'] = uuid.uuid4().hex
        request.session['started_at'] = timezone.now().isoformat()

    if count_visit:
        request.session['visits'] = request.session.get('visits', 0) + 1

    if not request.session.session_key:
        request.session.save()

    return request.session


def _get_logged_client(request) -> ClientAccount | None:
    client_id = request.session.get('client_account_id')
    if not client_id:
        return None
    client = ClientAccount.objects.filter(pk=client_id).first()
    if client is None:
        request.session.pop('client_account_id', None)
        request.session.pop('auth_user', None)
    return client


def _serialize_message(msg: ChatMessage) -> dict:
    local_dt = timezone.localtime(msg.created_at)
    return {
        'id': msg.id,
        'sender_role': msg.sender_role,
        'sender_name': msg.sender_name,
        'content': msg.content,
        'time': local_dt.strftime('%H:%M'),
        'date': local_dt.strftime('%d/%m/%Y'),
    }


def _serialize_task(task: ClientTask) -> dict:
    unread_count = task.messages.filter(read_by_client=False).exclude(sender_role='client').count()
    return {
        'id': task.id,
        'code': task.code,
        'kind': task.kind,
        'kind_label': task.kind_label,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'status_label': task.status_label,
        'badge_class': task.badge_class,
        'progress': task.progress,
        'agreed_value': task.agreed_value,
        'deadline': task.deadline,
        'seen_by_client': task.seen_by_client,
        'unread_count': unread_count,
        'url': reverse('core:client_task_detail', args=[task.id]),
    }


# ==============================================================================
# PUBLIC SITE, SHOWCASE, SOLUTIONS & BLOG
# ==============================================================================

def home(request):
    _ensure_visitor_session(request, count_visit=True)
    return render(
        request,
        'core/home.html',
        {
            'showcase_projects': data.SHOWCASE_PROJECTS,
            'solutions_list': data.SOLUTIONS_LIST,
            'blog_posts': data.BLOG_POSTS[:3],
            'instagram_url': data.INSTAGRAM_URL,
        },
    )


def showcase_list_view(request):
    _ensure_visitor_session(request, count_visit=False)
    return render(
        request,
        'core/showcase.html',
        {'projects': data.SHOWCASE_PROJECTS},
    )


def showcase_detail_view(request, slug):
    _ensure_visitor_session(request, count_visit=False)
    project = next((p for p in data.SHOWCASE_PROJECTS if p['slug'] == slug), None)
    if project is None:
        raise Http404('Projeto demonstrativo não encontrado')

    other_projects = [p for p in data.SHOWCASE_PROJECTS if p['slug'] != slug]
    return render(
        request,
        'core/showcase_subsite.html',
        {
            'project': project,
            'other_projects': other_projects,
        },
    )


def solutions_hub_view(request):
    _ensure_visitor_session(request, count_visit=False)
    return render(
        request,
        'core/solutions_hub.html',
        {'solutions': data.SOLUTIONS_LIST},
    )


def solution_processos_view(request):
    _ensure_visitor_session(request, count_visit=False)
    query = (request.GET.get('numero') or '').strip()
    result = None
    error = None

    if query:
        result, error = data.lookup_censored_processo(query)

    return render(
        request,
        'core/solution_processos.html',
        {
            'query': query,
            'sample_number': '0003503-18.2026.8.05.0191',
            'result': result,
            'error': error,
        },
    )


def solution_cnpj_view(request):
    _ensure_visitor_session(request, count_visit=False)
    query = (request.GET.get('cnpj') or '').strip()
    result = None
    error = None

    if query:
        result, error = data.lookup_censored_cnpj(query)

    return render(
        request,
        'core/solution_cnpj.html',
        {
            'query': query,
            'sample_cnpj': '07.575.096/0001-65',
            'result': result,
            'error': error,
        },
    )


def contact_unlimited_view(request):
    _ensure_visitor_session(request, count_visit=False)
    plano = (request.GET.get('plano') or 'corporativo').strip().lower()
    client = _get_logged_client(request)

    if client is None:
        next_url = f"{reverse('core:contact_unlimited')}?plano={plano}"
        auth_url = f"{reverse('core:auth')}?modo=login&aviso=login_necessario&next={next_url}"
        return redirect(auth_url)

    label_map = {
        'processos': 'Consulta Processual Sem Limites de Requisição',
        'cnpj': 'Consulta Cadastral de CNPJ Sem Limites de Requisição',
    }
    interesse = label_map.get(plano, 'Plano Corporativo Sem Limites de Requisição')
    texto_auto = f'Olá! Tenho interesse em contratar o plano de {interesse} e receber acesso dedicado.'

    # Evita duplicar se já mandou exatamente essa mensagem nos últimos segundos
    recent = ChatMessage.objects.filter(
        client=client,
        task__isnull=True,
        sender_role='client',
        content=texto_auto,
    ).exists()
    if not recent:
        ChatMessage.objects.create(
            client=client,
            task=None,
            sender_role='client',
            sender_name=client.name,
            content=texto_auto,
            read_by_client=True,
            read_by_admin=False,
        )

    return redirect('core:client_portal')


def blog_list_view(request):
    _ensure_visitor_session(request, count_visit=False)
    return render(
        request,
        'core/blog_list.html',
        {'posts': data.BLOG_POSTS},
    )


def blog_detail_view(request, slug):
    _ensure_visitor_session(request, count_visit=False)
    post = next((b for b in data.BLOG_POSTS if b['slug'] == slug), None)
    if post is None:
        raise Http404('Artigo não encontrado')

    related = [b for b in data.BLOG_POSTS if b['slug'] != slug][:2]
    return render(
        request,
        'core/blog_detail.html',
        {
            'post': post,
            'related_posts': related,
        },
    )


def sitemap_xml_view(request):
    base = f"{request.scheme}://{request.get_host()}"
    static_paths = [
        reverse('core:home'),
        reverse('core:showcase_list'),
        reverse('core:solutions_hub'),
        reverse('core:solution_processos'),
        reverse('core:solution_cnpj'),
        reverse('core:blog_list'),
    ]
    for proj in data.SHOWCASE_PROJECTS:
        static_paths.append(reverse('core:showcase_detail', args=[proj['slug']]))
    for post in data.BLOG_POSTS:
        static_paths.append(reverse('core:blog_detail', args=[post['slug']]))

    today = timezone.localdate().isoformat()
    urls_xml = ''.join(
        f'  <url><loc>{base}{path}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq></url>\n'
        for path in static_paths
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{urls_xml}'
        '</urlset>'
    )
    return HttpResponse(xml, content_type='application/xml; charset=utf-8')


# ==============================================================================
# AUTHENTICATION (/acesso/)
# ==============================================================================

def auth_view(request):
    _ensure_visitor_session(request, count_visit=False)

    active_tab = request.GET.get('modo', 'login')
    if active_tab not in ('login', 'cadastro'):
        active_tab = 'login'

    next_url = (request.GET.get('next') or request.POST.get('next') or '').strip()
    notice = None
    if request.GET.get('aviso') == 'login_necessario':
        notice = 'Entre na sua conta ou crie seu cadastro gratuito para iniciar o atendimento em tempo real com nossa equipe.'

    if request.method == 'POST':
        action = request.POST.get('action', 'login')
        email = (request.POST.get('email') or '').strip().lower()
        password = request.POST.get('password') or ''
        company = (request.POST.get('company') or '').strip()
        raw_name = (request.POST.get('name') or '').strip()

        if not email:
            notice = 'Informe um endereço de e-mail válido.'
        elif action == 'cadastro':
            password_confirm = request.POST.get('password_confirm')
            if password_confirm is not None and password != password_confirm:
                active_tab = 'cadastro'
                notice = 'As senhas informadas não coincidem.'
            elif ClientAccount.objects.filter(email=email).exists():
                active_tab = 'login'
                notice = 'Este e-mail já possui conta cadastrada. Faça login abaixo.'
            else:
                name = raw_name or email.split('@')[0].replace('.', ' ').title()
                account = ClientAccount(name=name, email=email, company=company)
                account.set_raw_password(password or 'buity123')
                account.save()

                ChatMessage.objects.create(
                    client=account,
                    task=None,
                    sender_role='admin',
                    sender_name='Atendimento BUITY',
                    content=(
                        f'Olá, {account.name}! Bem-vindo à BUITY. '
                        'Como podemos ajudar hoje? Você pode solicitar um sistema sob medida, '
                        'liberação de API sem limites ou suporte direto por aqui.'
                    ),
                    read_by_client=False,
                    read_by_admin=True,
                )

                request.session['client_account_id'] = account.id
                request.session['auth_user'] = {
                    'id': account.id,
                    'name': account.name,
                    'email': account.email,
                    'company': account.company,
                }
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                return redirect('core:client_portal')
        else:
            account = ClientAccount.objects.filter(email=email).first()
            if account is None:
                # Se ainda não existir, cria e autentica de forma fluida para facilitar o primeiro acesso
                name = raw_name or email.split('@')[0].replace('.', ' ').title()
                account = ClientAccount(name=name, email=email, company=company)
                account.set_raw_password(password or 'buity123')
                account.save()
                ChatMessage.objects.create(
                    client=account,
                    task=None,
                    sender_role='admin',
                    sender_name='Atendimento BUITY',
                    content=(
                        f'Olá, {account.name}! Estamos online no atendimento. '
                        'Envie sua mensagem abaixo para falar em tempo real com nossa equipe.'
                    ),
                    read_by_client=False,
                    read_by_admin=True,
                )
            elif not account.check_raw_password(password):
                active_tab = 'login'
                notice = 'Senha incorreta para este e-mail. Tente novamente.'
                return render(
                    request,
                    'core/auth.html',
                    {'active_tab': active_tab, 'notice': notice, 'next_url': next_url},
                )

            account.save(update_fields=['last_seen'])
            request.session['client_account_id'] = account.id
            request.session['auth_user'] = {
                'id': account.id,
                'name': account.name,
                'email': account.email,
                'company': account.company,
            }
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('core:client_portal')

    return render(
        request,
        'core/auth.html',
        {
            'active_tab': active_tab,
            'notice': notice,
            'next_url': next_url,
        },
    )


def logout_view(request):
    request.session.pop('client_account_id', None)
    request.session.pop('auth_user', None)
    return redirect('core:auth')


# ==============================================================================
# CLIENT PORTAL: REAL-TIME CHAT + DYNAMIC TASK/SUPPORT SESSIONS (/cliente/)
# ==============================================================================

def client_portal_view(request):
    _ensure_visitor_session(request, count_visit=False)
    client = _get_logged_client(request)
    if client is None:
        return redirect('core:auth')

    client.messages.filter(task__isnull=True, read_by_client=False).update(read_by_client=True)
    messages_qs = client.messages.filter(task__isnull=True)
    tasks_qs = client.tasks.all()

    return render(
        request,
        'core/client_portal.html',
        {
            'active_view': 'chat_principal',
            'client': client,
            'tasks': tasks_qs,
            'active_task': None,
            'chat_messages': messages_qs,
        },
    )


def client_task_detail_view(request, task_id):
    _ensure_visitor_session(request, count_visit=False)
    client = _get_logged_client(request)
    if client is None:
        return redirect('core:auth')

    task = get_object_or_404(ClientTask, pk=task_id, client=client)
    if not task.seen_by_client:
        task.seen_by_client = True
        task.save(update_fields=['seen_by_client'])

    task.messages.filter(read_by_client=False).update(read_by_client=True)
    messages_qs = task.messages.all()
    tasks_qs = client.tasks.all()

    return render(
        request,
        'core/client_portal.html',
        {
            'active_view': 'tarefa',
            'client': client,
            'tasks': tasks_qs,
            'active_task': task,
            'chat_messages': messages_qs,
        },
    )


def client_account_view(request):
    _ensure_visitor_session(request, count_visit=False)
    client = _get_logged_client(request)
    if client is None:
        return redirect('core:auth')

    saved = False
    if request.method == 'POST':
        name = (request.POST.get('name') or client.name).strip()
        company = (request.POST.get('company') or '').strip()
        phone = (request.POST.get('phone') or '').strip()
        client.name = name
        client.company = company
        client.phone = phone
        client.save(update_fields=['name', 'company', 'phone', 'last_seen'])
        request.session['auth_user'] = {
            'id': client.id,
            'name': client.name,
            'email': client.email,
            'company': client.company,
        }
        saved = True

    return render(
        request,
        'core/client_portal.html',
        {
            'active_view': 'conta',
            'client': client,
            'tasks': client.tasks.all(),
            'active_task': None,
            'saved': saved,
        },
    )


def client_sync_api(request):
    client = _get_logged_client(request)
    if client is None:
        return JsonResponse({'erro': 'Não autenticado'}, status=401)

    after_id = int(request.GET.get('after_id') or 0)
    task_id = request.GET.get('task_id')

    if task_id:
        task = get_object_or_404(ClientTask, pk=int(task_id), client=client)
        new_msgs = list(task.messages.filter(id__gt=after_id))
        task.messages.filter(id__gt=after_id, read_by_client=False).update(read_by_client=True)
        active_task_data = _serialize_task(task)
    else:
        new_msgs = list(client.messages.filter(task__isnull=True, id__gt=after_id))
        client.messages.filter(task__isnull=True, id__gt=after_id, read_by_client=False).update(read_by_client=True)
        active_task_data = None

    main_unread = client.messages.filter(task__isnull=True, read_by_client=False).exclude(sender_role='client').count()
    tasks_payload = [_serialize_task(t) for t in client.tasks.all()]

    return JsonResponse(
        {
            'messages': [_serialize_message(m) for m in new_msgs],
            'tasks': tasks_payload,
            'active_task': active_task_data,
            'main_unread': main_unread,
        }
    )


@require_POST
def client_send_message(request):
    client = _get_logged_client(request)
    if client is None:
        return JsonResponse({'erro': 'Não autenticado'}, status=401)

    content = (request.POST.get('content') or '').strip()
    if not content:
        return JsonResponse({'erro': 'Mensagem vazia'}, status=400)

    task_id = request.POST.get('task_id')
    task = None
    if task_id:
        task = get_object_or_404(ClientTask, pk=int(task_id), client=client)

    msg = ChatMessage.objects.create(
        client=client,
        task=task,
        sender_role='client',
        sender_name=client.name,
        content=content,
        read_by_client=True,
        read_by_admin=False,
    )
    client.save(update_fields=['last_seen'])
    return JsonResponse({'message': _serialize_message(msg)})


# ==============================================================================
# ADMIN MANAGEMENT SYSTEM (/gestao/) — LIVE INBOX + DYNAMIC TASK CREATION
# ==============================================================================

def _serialize_admin_client(c: ClientAccount) -> dict:
    unread_main = c.messages.filter(task__isnull=True, read_by_admin=False, sender_role='client').count()
    unread_tasks = c.messages.filter(task__isnull=False, read_by_admin=False, sender_role='client').count()
    last_msg = c.messages.order_by('-created_at').first()
    return {
        'id': c.id,
        'name': c.name,
        'email': c.email,
        'company': c.company or 'Pessoa Física / Individual',
        'unread_main': unread_main,
        'unread_tasks': unread_tasks,
        'unread_total': unread_main + unread_tasks,
        'tasks_count': c.tasks.count(),
        'last_preview': (last_msg.content[:52] + '…' if last_msg and len(last_msg.content) > 52 else (last_msg.content if last_msg else 'Sem mensagens')),
        'url': f"{reverse('core:admin_inbox')}?cliente={c.id}",
    }


def admin_inbox_view(request):
    _ensure_visitor_session(request, count_visit=False)
    clients_qs = list(ClientAccount.objects.all())

    selected_id = request.GET.get('cliente')
    selected_client = None
    if selected_id and selected_id.isdigit():
        selected_client = ClientAccount.objects.filter(pk=int(selected_id)).first()
    if selected_client is None and clients_qs:
        selected_client = clients_qs[0]

    chat_messages = []
    client_tasks = []
    if selected_client:
        selected_client.messages.filter(task__isnull=True, read_by_admin=False).update(read_by_admin=True)
        chat_messages = list(selected_client.messages.filter(task__isnull=True))
        client_tasks = list(selected_client.tasks.all())

    total_tasks = ClientTask.objects.count()
    open_tasks = ClientTask.objects.exclude(status='concluida').count()
    unread_global = ChatMessage.objects.filter(read_by_admin=False, sender_role='client').count()

    return render(
        request,
        'core/dashboard.html',
        {
            'admin_tab': 'atendimento',
            'clients_list': [_serialize_admin_client(c) for c in clients_qs],
            'selected_client': selected_client,
            'chat_messages': chat_messages,
            'client_tasks': client_tasks,
            'kpi_clients': len(clients_qs),
            'kpi_total_tasks': total_tasks,
            'kpi_open_tasks': open_tasks,
            'kpi_unread': unread_global,
        },
    )


@require_POST
def admin_create_task_view(request):
    client_id = int(request.POST.get('client_id') or 0)
    client = get_object_or_404(ClientAccount, pk=client_id)

    kind = (request.POST.get('kind') or 'projeto').strip()
    title = (request.POST.get('title') or '').strip()
    description = (request.POST.get('description') or '').strip()
    agreed_value = (request.POST.get('agreed_value') or 'Sob acordo').strip()
    deadline = (request.POST.get('deadline') or 'Em definição').strip()

    if not title:
        return redirect(f"{reverse('core:admin_inbox')}?cliente={client.id}")

    prefix = 'SUP' if kind == 'suporte' else ('API' if kind == 'api' else 'TSK')
    seq = 1001 + ClientTask.objects.count()
    code = f'{prefix}-{seq}'
    while ClientTask.objects.filter(code=code).exists():
        seq += 1
        code = f'{prefix}-{seq}'

    task = ClientTask.objects.create(
        client=client,
        code=code,
        kind=kind,
        title=title,
        description=description or 'Sessão criada pela equipe de gestão da BUITY.',
        status='em_andamento',
        progress=10,
        agreed_value=agreed_value or 'Sob acordo',
        deadline=deadline or 'Em definição',
        seen_by_client=False,
    )

    # Mensagem automática no chat principal avisando o cliente na hora
    ChatMessage.objects.create(
        client=client,
        task=None,
        sender_role='system',
        sender_name='Sistema BUITY',
        content=f'Nova sessão liberada no seu painel: [{task.code}] {task.title} ({task.kind_label}). Clique na barra lateral para acompanhar e conversar sobre ela!',
        read_by_client=False,
        read_by_admin=True,
    )

    # Mensagem de abertura dentro do chat exclusivo da tarefa
    ChatMessage.objects.create(
        client=client,
        task=task,
        sender_role='admin',
        sender_name='Equipe BUITY',
        content=f'Sessão dedicada aberta para "{task.title}". Utilize este chat para alinhamentos, arquivos, dúvidas e acompanhamento em tempo real desta entrega.',
        read_by_client=False,
        read_by_admin=True,
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'task_id': task.id, 'redirect': reverse('core:admin_task_detail', args=[task.id])})

    return redirect('core:admin_task_detail', task_id=task.id)


def admin_tasks_view(request):
    _ensure_visitor_session(request, count_visit=False)
    kind_filter = (request.GET.get('tipo') or '').strip()
    qs = ClientTask.objects.select_related('client').all()
    if kind_filter:
        qs = qs.filter(kind=kind_filter)

    tasks_annotated = []
    for t in qs:
        unread = t.messages.filter(read_by_admin=False, sender_role='client').count()
        tasks_annotated.append({'obj': t, 'unread': unread})

    return render(
        request,
        'core/dashboard.html',
        {
            'admin_tab': 'tarefas',
            'tasks_list': tasks_annotated,
            'kind_filter': kind_filter,
            'kpi_clients': ClientAccount.objects.count(),
            'kpi_total_tasks': ClientTask.objects.count(),
            'kpi_open_tasks': ClientTask.objects.exclude(status='concluida').count(),
            'kpi_unread': ChatMessage.objects.filter(read_by_admin=False, sender_role='client').count(),
        },
    )


def admin_task_detail_view(request, task_id):
    _ensure_visitor_session(request, count_visit=False)
    task = get_object_or_404(ClientTask.objects.select_related('client'), pk=task_id)
    task.messages.filter(read_by_admin=False).update(read_by_admin=True)

    return render(
        request,
        'core/dashboard.html',
        {
            'admin_tab': 'tarefa_detalhe',
            'active_task': task,
            'selected_client': task.client,
            'chat_messages': list(task.messages.all()),
            'kpi_clients': ClientAccount.objects.count(),
            'kpi_total_tasks': ClientTask.objects.count(),
            'kpi_open_tasks': ClientTask.objects.exclude(status='concluida').count(),
            'kpi_unread': ChatMessage.objects.filter(read_by_admin=False, sender_role='client').count(),
        },
    )


@require_POST
def admin_update_task_view(request, task_id):
    task = get_object_or_404(ClientTask, pk=task_id)
    old_status = task.status
    old_progress = task.progress

    status = (request.POST.get('status') or task.status).strip()
    progress = max(0, min(100, int(request.POST.get('progress') or task.progress)))
    description = (request.POST.get('description') or task.description).strip()
    agreed_value = (request.POST.get('agreed_value') or task.agreed_value).strip()
    deadline = (request.POST.get('deadline') or task.deadline).strip()

    if status == 'concluida':
        progress = 100

    task.status = status
    task.progress = progress
    task.description = description
    task.agreed_value = agreed_value
    task.deadline = deadline
    task.save()

    if old_status != task.status or old_progress != task.progress:
        ChatMessage.objects.create(
            client=task.client,
            task=task,
            sender_role='system',
            sender_name='Atualização de Andamento',
            content=f'Status atualizado para "{task.status_label}" · Progresso em {task.progress}%.',
            read_by_client=False,
            read_by_admin=True,
        )

    return redirect('core:admin_task_detail', task_id=task.id)


def admin_clients_view(request):
    _ensure_visitor_session(request, count_visit=False)
    q = (request.GET.get('q') or '').strip()
    qs = ClientAccount.objects.all()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(company__icontains=q))

    return render(
        request,
        'core/dashboard.html',
        {
            'admin_tab': 'clientes',
            'clients_list': [_serialize_admin_client(c) for c in qs],
            'search_query': q,
            'kpi_clients': ClientAccount.objects.count(),
            'kpi_total_tasks': ClientTask.objects.count(),
            'kpi_open_tasks': ClientTask.objects.exclude(status='concluida').count(),
            'kpi_unread': ChatMessage.objects.filter(read_by_admin=False, sender_role='client').count(),
        },
    )


def admin_sync_api(request):
    after_id = int(request.GET.get('after_id') or 0)
    client_id = request.GET.get('client_id')
    task_id = request.GET.get('task_id')

    new_msgs = []
    if task_id and task_id.isdigit():
        task = get_object_or_404(ClientTask, pk=int(task_id))
        new_msgs = list(task.messages.filter(id__gt=after_id))
        task.messages.filter(id__gt=after_id, read_by_admin=False).update(read_by_admin=True)
    elif client_id and client_id.isdigit():
        client = ClientAccount.objects.filter(pk=int(client_id)).first()
        if client:
            new_msgs = list(client.messages.filter(task__isnull=True, id__gt=after_id))
            client.messages.filter(task__isnull=True, id__gt=after_id, read_by_admin=False).update(read_by_admin=True)

    clients_payload = [_serialize_admin_client(c) for c in ClientAccount.objects.all()]
    unread_global = ChatMessage.objects.filter(read_by_admin=False, sender_role='client').count()

    return JsonResponse(
        {
            'messages': [_serialize_message(m) for m in new_msgs],
            'clients': clients_payload,
            'unread_global': unread_global,
        }
    )


@require_POST
def admin_send_message(request):
    content = (request.POST.get('content') or '').strip()
    sender_name = (request.POST.get('sender_name') or 'Atendente BUITY').strip()
    if not content:
        return JsonResponse({'erro': 'Mensagem vazia'}, status=400)

    task_id = request.POST.get('task_id')
    if task_id:
        task = get_object_or_404(ClientTask, pk=int(task_id))
        client = task.client
    else:
        client_id = int(request.POST.get('client_id') or 0)
        client = get_object_or_404(ClientAccount, pk=client_id)
        task = None

    msg = ChatMessage.objects.create(
        client=client,
        task=task,
        sender_role='admin',
        sender_name=sender_name,
        content=content,
        read_by_client=False,
        read_by_admin=True,
    )
    return JsonResponse({'message': _serialize_message(msg)})


def health(request):
    return JsonResponse({'status': 'ok'})
