from django.http import JsonResponse

from apps.core.views import BaseApiView
from apps.operacao.services import (
    top_clientes, top_status, top_grupos, top_tipo_ocorrencia,
    top_categoria, top_sub_categoria,
)


class OperacoesDataView(BaseApiView):
    def get(self, request):
        dias = int(request.GET.get('days', 30))
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')

        return JsonResponse({
            'status': 'success',
            'top_clientes': top_clientes(dias, date_from, date_to),
            'top_status': top_status(dias, date_from, date_to),
            'top_grupos': top_grupos(dias, date_from, date_to),
            'top_tipo_ocorrencia': top_tipo_ocorrencia(dias, date_from, date_to),
            'top_categoria': top_categoria(dias, date_from, date_to),
            'top_sub_categoria': top_sub_categoria(dias, date_from, date_to),
        })