from django.urls import path
from apps.insights import views

urlpatterns = [
    path('chamados/criados/', views.TotalChamadosCriadosView.as_view()),
    path('chamados/finalizados/', views.TotalChamadosFinalizadosView.as_view()),
    path('chamados/abertos/', views.ChamadosEmAbertoView.as_view()),
    path('chamados/abertos/status/', views.AbertosVsResolvidosPeriodoView.as_view()),
    path('chamados/por-operador/', views.ChamadosPorOperadorPeriodoView.as_view()),
    path('sla/', views.SlaInsightsView.as_view()),
    path('csat/', views.CsatView.as_view()),
    path('nps/', views.NpsView.as_view()),
    path('ces/', views.CesView.as_view()),
    path('tma-tms/', views.TmaTmsView.as_view()),
    path('fcr/', views.FcrView.as_view()),
    path('reabertos/', views.ReabertosView.as_view()),
    path('ligacoes/atendidas/', views.LigacoesAtendidasView.as_view()),
    path('ligacoes/perdidas/', views.LigacoesPerdidasView.as_view()),
    path('ligacoes/efetuadas/', views.ChamadasEfetuadasView.as_view()),
    path('ligacoes/transferidas/', views.ChamadasTransferidasView.as_view()),
    path('tickets/canal/', views.TicketsPorCanalView.as_view()),
    path('tmin-tmax/', views.TminTmaxView.as_view()),
    path('operadores/', views.GetOperadoresView.as_view()),
    path('grupos/', views.GetGruposView.as_view()),
    path('data/', views.InsightsDataView.as_view()),
    #monitor
    path('monitor/', views.MonitorDataView.as_view()),
]