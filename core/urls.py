from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    # Público & Institucional
    path('', views.home, name='home'),
    path('projetos/', views.showcase_list_view, name='showcase_list'),
    path('projetos/<slug:slug>/', views.showcase_detail_view, name='showcase_detail'),

    # Soluções & Subsites de Consulta (Processos + CNPJ)
    path('solucoes/', views.solutions_hub_view, name='solutions_hub'),
    path('solucoes/consulta-processual/', views.solution_processos_view, name='solution_processos'),
    path('solucoes/consulta-cnpj/', views.solution_cnpj_view, name='solution_cnpj'),
    path('contratar-ilimitado/', views.contact_unlimited_view, name='contact_unlimited'),

    # Blog & Sitemap SEO
    path('blog/', views.blog_list_view, name='blog_list'),
    path('blog/<slug:slug>/', views.blog_detail_view, name='blog_detail'),
    path('sitemap.xml', views.sitemap_xml_view, name='sitemap_xml'),

    # Autenticação & Área do Cliente (Chat em Tempo Real + Tarefas/Suporte)
    path('acesso/', views.auth_view, name='auth'),
    path('sair/', views.logout_view, name='logout'),
    path('cliente/', views.client_portal_view, name='client_portal'),
    path('cliente/conta/', views.client_account_view, name='client_account'),
    path('cliente/tarefa/<int:task_id>/', views.client_task_detail_view, name='client_task_detail'),
    path('cliente/sync/', views.client_sync_api, name='client_sync_api'),
    path('cliente/mensagem/', views.client_send_message, name='client_send_message'),

    # Painel de Gestão Administrativa (Atendimento em Tempo Real + Criação de Tarefas/Suporte)
    path('gestao/', views.admin_inbox_view, name='dashboard'),
    path('gestao/atendimento/', views.admin_inbox_view, name='admin_inbox'),
    path('gestao/tarefas/', views.admin_tasks_view, name='admin_tasks'),
    path('gestao/tarefa/criar/', views.admin_create_task_view, name='admin_create_task'),
    path('gestao/tarefa/<int:task_id>/', views.admin_task_detail_view, name='admin_task_detail'),
    path('gestao/tarefa/<int:task_id>/atualizar/', views.admin_update_task_view, name='admin_update_task'),
    path('gestao/clientes/', views.admin_clients_view, name='admin_clients'),
    path('gestao/sync/', views.admin_sync_api, name='admin_sync_api'),
    path('gestao/mensagem/', views.admin_send_message, name='admin_send_message'),
    path('painel/', views.admin_inbox_view, name='legacy_dashboard'),

    path('health/', views.health, name='health'),
]
