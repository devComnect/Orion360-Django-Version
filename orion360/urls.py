from django.contrib import admin
from django.urls import path, include
from apps.core.views import login_view
from apps.core.page_views import InsightsView, OperacoesView, OkrsView, AgentePainelView, MonitorView
from apps.core.views import login_view, logout_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/dashboard/', include('apps.dashboard.urls')),
    path('api/insights/', include('apps.insights.urls')),
    path('api/operadores/', include('apps.operadores.urls')),
    path('api/filas/', include('apps.filas.urls')),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/operacoes/', include('apps.operacao.urls')),
    path('api/okrs/', include('apps.okrs.urls')),
    path('okrs/', OkrsView.as_view(), name='okrs'),
    path('login/', login_view, name='login'),
    path('insights/', InsightsView.as_view(), name='insights'),
    path('operacoes/', OperacoesView.as_view(), name='operacoes'),
    path('painel/', AgentePainelView.as_view(), name='agente_painel'),
    path('monitor/', MonitorView.as_view(), name='monitor'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
]