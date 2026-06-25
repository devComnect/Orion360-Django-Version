from django.urls import path
from apps.filas import views

urlpatterns = [
    path('suporte/', views.FilaSuporteView.as_view()),
    path('vyrtos/', views.FilaVyrtosView.as_view()),
    path('agentes/', views.AgentesOnlineView.as_view()),
]