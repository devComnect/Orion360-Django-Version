from django.urls import path
from apps.operacao.views import OperacoesDataView

app_name = 'operacao'

urlpatterns = [
    path('data/', OperacoesDataView.as_view(), name='operacoes_data'),
]