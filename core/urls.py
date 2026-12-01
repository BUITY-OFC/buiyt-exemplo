from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('acesso/', views.auth_view, name='auth'),
    path('painel/', views.dashboard_view, name='dashboard'),
    path('painel/<slug:section>/', views.dashboard_view, name='dashboard_section'),
    path('sair/', views.logout_view, name='logout'),
    path('health/', views.health, name='health'),
]
