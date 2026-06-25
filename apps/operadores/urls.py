from django.urls import path
from apps.operadores import views

urlpatterns = [
    path('performance/', views.PerformanceColaboradorView.as_view()),
    path('tickets/', views.TicketsOperadorView.as_view()),
    path('sla/', views.SlaOperadorView.as_view()),
    path('chamados/abertos/', views.ChamadosAbertosOperadorView.as_view()),
    path('csat/', views.CsatOperadorView.as_view()),
    path('tma-tms/', views.TmaTmsOperadorView.as_view()),
    path('fcr/', views.FcrOperadorView.as_view()),
    path('reabertos/', views.ReabertosOperadorView.as_view()),
    path('tmin-tmax/', views.TminTmaxOperadorView.as_view()),
    path('ligacoes/transferidas/', views.ChamadasTransferidasOperadorView.as_view()),
    path('ligacoes/efetuadas/', views.ChamadasEfetuadasOperadorView.as_view()),
]