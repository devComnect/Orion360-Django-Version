# apps/okrs/views.py
import json
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.utils import timezone
from apps.core.views import BaseApiView
from apps.okrs import services
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.shortcuts import render

def _parse_periodo(request):
    dias = int(request.GET.get('days', 30))
    date_from_str = request.GET.get('date_from')
    date_to_str = request.GET.get('date_to')

    if date_from_str and date_to_str:
        date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date()
        date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date()
    else:
        date_to = timezone.now().date()
        date_from = date_to - timedelta(days=dias)

    return date_from, date_to


class OkrsDataView(BaseApiView):
    def get(self, request):
        date_from, date_to = _parse_periodo(request)
        return JsonResponse({
            'kpis': {
                'reabertos': services.calcular_reabertos(date_from, date_to),
                'fcr':       services.calcular_fcr(date_from, date_to),
                'tma_tms':   services.calcular_tma_tms(date_from, date_to),
                'sla':       services.calcular_sla(date_from, date_to),
                'csat':      services.calcular_csat(date_from, date_to),
            },
            'series_mensais': {
                'sla':       services.serie_mensal_sla(date_from, date_to),
                'fcr':       services.serie_mensal_fcr(date_from, date_to),
                'tma_tms':   services.serie_mensal_tma_tms(date_from, date_to),
                'csat':      services.serie_mensal_csat(date_from, date_to),
                'reabertos': services.serie_mensal_reabertos(date_from, date_to),
            },
            'series_acumuladas': {
                'sla':     services.serie_acumulada_sla(date_from, date_to),
                'fcr':     services.serie_acumulada_fcr(date_from, date_to),
                'tma_tms': services.serie_acumulada_tma_tms(date_from, date_to),
                'csat':    services.serie_acumulada_csat(date_from, date_to),
            },
        })



class MetasView(BaseApiView):
    def get(self, request):
        metas = services.get_metas()
        if not metas:
            return JsonResponse({'error': 'Nenhuma meta definida'}, status=404)
        return JsonResponse({
            'reabertos': metas.reabertos, 'fcr': metas.fcr,
            'tma': metas.tma, 'tms': metas.tms,
            'tmin': metas.tmin, 'tmax': metas.tmax,
            'sla_atendimento_prazo': metas.sla_atendimento_prazo,
            'sla_resolucao_prazo':   metas.sla_resolucao_prazo,
            'csat': metas.csat,
        })

    def post(self, request):
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON inválido'}, status=400)
        metas = services.set_metas(data)
        return JsonResponse({'status': 'success', 'id': metas.pk})
    