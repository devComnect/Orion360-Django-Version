import json
from django.http import JsonResponse
from django.views import View
from apps.core.views import BaseApiView
from apps.operadores.services import (
    performance_colaborador, tickets_operador, sla_operador,
    chamados_abertos_operador, chamadas_transferidas_operador,
    chamadas_efetuadas_operador,
)
from apps.insights.services import calcular_csat, calcular_tma_tms, fcr, reabertos, tmin_tmax


def _body(request) -> dict:
    try:
        return json.loads(request.body or '{}')
    except (ValueError, TypeError):
        return {}


class PerformanceColaboradorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        if not nome:
            return JsonResponse({'status': 'error', 'message': 'Nome não fornecido'}, status=400)
        return JsonResponse({'status': 'success', 'dados': performance_colaborador(nome, dias)})


class TicketsOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        if not nome:
            return JsonResponse({'status': 'error', 'message': 'Nome não fornecido'}, status=400)
        result = tickets_operador(nome, dias)
        return JsonResponse({'status': 'success', **result})


class SlaOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **sla_operador(nome, dias)})


class ChamadosAbertosOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        if not nome:
            return JsonResponse({'status': 'error', 'message': 'Nome não fornecido'}, status=400)
        return JsonResponse({'status': 'success', **chamados_abertos_operador(nome, dias)})


class CsatOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **calcular_csat(dias, operador=nome)})


class TmaTmsOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **calcular_tma_tms(dias, operador=nome)})


class FcrOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip().lower()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **fcr(dias, operador=nome)})


class ReabertosOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip().lower()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **reabertos(dias, operador=nome)})


class TminTmaxOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', **tmin_tmax(dias, operador=nome)})


class ChamadasTransferidasOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip().lower()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', 'total_ligacoes': chamadas_transferidas_operador(nome, dias)})


class ChamadasEfetuadasOperadorView(BaseApiView):
    def post(self, request):
        data = _body(request)
        nome = data.get('nome', '').strip().lower()
        dias = int(data.get('dias', 1))
        return JsonResponse({'status': 'success', 'total_ligacoes': chamadas_efetuadas_operador(nome, dias)})