from django.urls import path
from apps.dashboard import views

urlpatterns = [
    path('sla/suporte/', views.SlaAndamentoSuporteView.as_view()),
    path('sla/grupos/', views.SlaAndamentoGruposView.as_view()),
    path('chamados/por-grupo/', views.ChamadosPorGrupoMesView.as_view()),
    path('chamados/abertos-vs-resolvidos/', views.AbertosVsResolvidosHojeView.as_view()),
    path('atendentes/desempenho/', views.DesempenhoAtendentesHojeView.as_view()),
    path('atendentes/desempenho/vyrtos/', views.DesempenhoVyrtosHojeView.as_view()),
    path('chamados/total-fila/', views.TotalChamadosFilaView.as_view()),
]