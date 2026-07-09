import json
from django.http import JsonResponse
from apps.core.views import BaseApiView
from django.views import View
from apps.insights.services import (
    total_chamados_criados, total_chamados_finalizados, chamados_em_aberto,
    calcular_sla, calcular_csat, calcular_nps, calcular_ces, calcular_tma_tms,
    fcr, reabertos, ligacoes_atendidas, ligacoes_perdidas, chamadas_efetuadas,
    chamadas_transferidas, tickets_por_canal, tmin_tmax, get_operadores, get_grupos,
)


def _dias(request) -> int:
    try:
        body = json.loads(request.body or '{}')
        return int(body.get('dias', request.GET.get('dias', 1)))
    except (ValueError, TypeError):
        return 1


class TotalChamadosCriadosView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_chamados': total_chamados_criados(_dias(request))})


class TotalChamadosFinalizadosView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_chamados': total_chamados_finalizados(_dias(request))})


class ChamadosEmAbertoView(BaseApiView):
    def post(self, request):
        data = chamados_em_aberto(_dias(request))
        return JsonResponse({'status': 'success', **data})


class SlaInsightsView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **calcular_sla(_dias(request))})


class CsatView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **calcular_csat(_dias(request))})


class NpsView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **calcular_nps(_dias(request))})


class CesView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **calcular_ces(_dias(request))})


class TmaTmsView(View):
    def get(self, request):
        dias = int(request.GET.get('dias', 1))
        return JsonResponse({'status': 'success', **calcular_tma_tms(dias)})


class FcrView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **fcr(_dias(request))})


class ReabertosView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **reabertos(_dias(request))})


class LigacoesAtendidasView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_ligacoes': ligacoes_atendidas(_dias(request))})


class LigacoesPerdidasView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_ligacoes': ligacoes_perdidas(_dias(request))})


class ChamadasEfetuadasView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_ligacoes': chamadas_efetuadas(_dias(request))})


class ChamadasTransferidasView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'total_ligacoes': chamadas_transferidas(_dias(request))})


class TicketsPorCanalView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', 'data': tickets_por_canal(_dias(request))})


class TminTmaxView(BaseApiView):
    def post(self, request):
        return JsonResponse({'status': 'success', **tmin_tmax(_dias(request))})


class AbertosVsResolvidosPeriodoView(BaseApiView):
    def post(self, request):
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        from datetime import datetime, timedelta
        from apps.deskmanager.models import Chamado

        dias = _dias(request)
        data_limite = datetime.now() - timedelta(days=dias)

        abertos = dict(
            Chamado.objects.filter(data_criacao__gte=data_limite)
            .exclude(nome_status='Cancelado')
            .annotate(dia=TruncDate('data_criacao'))
            .values('dia').annotate(total=Count('id'))
            .values_list('dia', 'total')
        )
        resolvidos = dict(
            Chamado.objects.filter(data_criacao__gte=data_limite, nome_status='Resolvido')
            .annotate(dia=TruncDate('data_criacao'))
            .values('dia').annotate(total=Count('id'))
            .values_list('dia', 'total')
        )

        dias_set = sorted(set(abertos) | set(resolvidos))
        return JsonResponse({
            'status': 'success',
            'labels': [d.strftime('%d/%m') for d in dias_set],
            'datasets': [
                {'label': 'Abertos', 'data': [abertos.get(d, 0) for d in dias_set]},
                {'label': 'Resolvidos', 'data': [resolvidos.get(d, 0) for d in dias_set]},
            ],
            'resumo': {
                'abertos': sum(abertos.values()),
                'resolvidos': sum(resolvidos.values()),
                'diferenca': sum(abertos.values()) - sum(resolvidos.values()),
            },
        })


class GetOperadoresView(View):
    def get(self, request):
        ops = get_operadores()
        return JsonResponse({'status': 'success', 'operadores': ops, 'total': len(ops)})


class GetGruposView(View):
    def get(self, request):
        grupos = get_grupos()
        return JsonResponse({'status': 'success', 'grupos': grupos, 'total': len(grupos)})


class ChamadosPorOperadorPeriodoView(BaseApiView):
    def post(self, request):
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        from datetime import datetime, timedelta
        from apps.deskmanager.models import Chamado
        import random

        dias = _dias(request)
        data_limite = datetime.now() - timedelta(days=dias)

        resultados = (
            Chamado.objects.filter(data_criacao__gte=data_limite)
            .values('operador').annotate(total=Count('id')).order_by('-total')
        )
        labels = [r['operador'] or 'Sem operador' for r in resultados]
        dados = [r['total'] for r in resultados]
        random.seed(42)
        cores = [f'#{random.randint(0, 0xFFFFFF):06x}' for _ in labels]

        return JsonResponse({
            'status': 'success',
            'data': {'labels': labels, 'datasets': [{'data': dados, 'backgroundColor': cores}]},
        })
    
class InsightsDataView(BaseApiView):
    def get(self, request):
        from datetime import datetime, timedelta
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        from django.utils import timezone
        from apps.deskmanager.models import Chamado

        dias = int(request.GET.get('days', 30))
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')

        if date_from and date_to:
            data_inicio = timezone.make_aware(datetime.strptime(date_from, '%Y-%m-%d'))
            data_fim = timezone.make_aware(datetime.strptime(date_to, '%Y-%m-%d').replace(hour=23, minute=59, second=59))
        else:
            data_fim = timezone.now()
            data_inicio = data_fim - timedelta(days=dias)

        qs_periodo = Chamado.objects.filter(data_criacao__range=(data_inicio, data_fim))

        # abertos vs resolvidos por dia
        abertos_qs = dict(
            qs_periodo.exclude(nome_status='Cancelado')
            .annotate(dia=TruncDate('data_criacao'))
            .values('dia').annotate(total=Count('id'))
            .values_list('dia', 'total')
        )
        resolvidos_qs = dict(
            qs_periodo.filter(nome_status='Resolvido')
            .annotate(dia=TruncDate('data_criacao'))
            .values('dia').annotate(total=Count('id'))
            .values_list('dia', 'total')
        )
        dias_set = sorted(set(abertos_qs) | set(resolvidos_qs))

        # abertos vs status por grupo
        STATUS_ABERTOS = ['Andamento', 'Aguardando Aprovação', 'Aguardando Terceiros', 'Aguardando Cliente']
        STATUS_COLORS = {
            'Andamento': '#facc15',
            'Aguardando Aprovação': '#a78bfa',
            'Aguardando Terceiros': '#60a5fa',
            'Aguardando Cliente': '#34d399',
        }
        grupos = list(
            Chamado.objects.filter(nome_status__in=STATUS_ABERTOS)
            .values_list('nome_grupo', flat=True).distinct().order_by('nome_grupo')
        )
        abertos_status_raw = (
            Chamado.objects.filter(nome_status__in=STATUS_ABERTOS)
            .values('nome_grupo', 'nome_status').annotate(total=Count('id'))
        )
        agrupado_status = {g: {s: 0 for s in STATUS_ABERTOS} for g in grupos}
        for r in abertos_status_raw:
            if r['nome_grupo'] in agrupado_status:
                agrupado_status[r['nome_grupo']][r['nome_status']] = r['total']

        abertos_status_datasets = [
            {
                'label': status,
                'data': [agrupado_status[g][status] for g in grupos],
                'backgroundColor': STATUS_COLORS.get(status, '#888'),
            }
            for status in STATUS_ABERTOS
        ]

        # tickets por operador
        por_operador = list(
            qs_periodo.exclude(operador='').exclude(operador=None)
            .values('operador').annotate(total=Count('id')).order_by('-total')
        )

        # sla suporte geral
        def sla_distribution(qs):
            total = qs.count() or 1

            def categorizar(qs_field, valor_normal, valores_critico, valor_expirado):
                normal = qs.filter(**{qs_field: valor_normal}).count()
                critico = qs.filter(**{f'{qs_field}__in': valores_critico}).count()
                expirado = qs.filter(**{f'{qs_field}__icontains': valor_expirado}).count()
                return normal, critico, expirado

            atend_normal, atend_critico, atend_exp = categorizar(
                'status_sla_atendimento', 'Normal', ['Atenção', 'Urgente'], 'Expirado'
            )
            resol_normal, resol_critico, resol_exp = categorizar(
                'status_sla_resolucao', 'Normal', ['Atenção', 'Urgente'], 'Expirado'
            )

            return {
                'labels': ['Dentro do Prazo', 'Prazo Crítico', 'Expirado'],
                'datasets': [
                    {
                        'label': 'Atendimento',
                        'data': [
                            round(atend_normal/total*100, 1),
                            round(atend_critico/total*100, 1),
                            round(atend_exp/total*100, 1),
                        ],
                        'backgroundColor': ['#22c55e', '#f59e0b', '#ef4444'],
                    },
                    {
                        'label': 'Resolução',
                        'data': [
                            round(resol_normal/total*100, 1),
                            round(resol_critico/total*100, 1),
                            round(resol_exp/total*100, 1),
                        ],
                        'backgroundColor': ['#22c55e', '#f59e0b', '#ef4444'],
                    },
                ],
            }


        sla_suporte = sla_distribution(qs_periodo)

        # sla por grupo
        grupos_sla = list(qs_periodo.values_list('nome_grupo', flat=True).distinct().order_by('nome_grupo'))
        sla_grupo_datasets = []
        for status_label, field, lookup_type, lookup_val, color in [
            ('Atend. No Prazo', 'status_sla_atendimento', 'exact', 'Normal', '#22c55e'),
            ('Atend. Expirado', 'status_sla_atendimento', 'icontains', 'Expirado', '#ef4444'),
            ('Resol. No Prazo', 'status_sla_resolucao', 'exact', 'Normal', '#60a5fa'),
            ('Resol. Expirado', 'status_sla_resolucao', 'icontains', 'Expirado', '#f59e0b'),
        ]:
            filtro = {f'{field}__{lookup_type}': lookup_val}
            contagens = dict(
                qs_periodo.filter(**filtro)
                .values('nome_grupo').annotate(total=Count('id'))
                .values_list('nome_grupo', 'total')
            )
            totais = dict(
                qs_periodo.values('nome_grupo').annotate(total=Count('id'))
                .values_list('nome_grupo', 'total')
            )
            sla_grupo_datasets.append({
                'label': status_label,
                'data': [round(contagens.get(g, 0) / (totais.get(g, 1)) * 100, 1) for g in grupos_sla],
                'backgroundColor': color,
            })

        # kpis
        sla = calcular_sla(dias)
        csat = calcular_csat(dias)
        nps = calcular_nps(dias)
        ces = calcular_ces(dias)
        tma = calcular_tma_tms(dias)
        _fcr = fcr(dias)
        _reab = reabertos(dias)
        _lig_at = ligacoes_atendidas(dias)
        _lig_pe = ligacoes_perdidas(dias)
        _lig_ef = chamadas_efetuadas(dias)
        _lig_tr = chamadas_transferidas(dias)
        _tmin_tmax = tmin_tmax(dias)
        _criados = total_chamados_criados(dias)
        _finalizados = total_chamados_finalizados(dias)
        _abertos = chamados_em_aberto(dias)

        return JsonResponse({
            'kpi': {
                'chamados': {
                    'criados': _criados,
                    'resolvidos': _finalizados,
                    'abertos': _abertos.get('total', 0),
                    'reabertos': _reab.get('total_reabertos', 0),
                    'reabertos_pct': round(_reab.get('total_reabertos', 0) / _reab.get('total_chamados', 1) * 100, 2) if _reab.get('total_chamados') else 0,
                    'fcr': _fcr.get('total_fcr', 0),
                    'fcr_pct': _fcr.get('percentual_fcr', 0),
                },
                'ligacoes': {
                    'atendidas': _lig_at,
                    'efetuadas': _lig_ef,
                    'perdidas': _lig_pe,
                    'transferidas': _lig_tr,
                },
                'tempo': {
                    'tma': tma.get('media_tma', '--'),
                    'tms': tma.get('media_tms', '--'),
                    'tmin': _tmin_tmax.get('tmin_media', '--'),
                    'tmax': _tmin_tmax.get('tmax_media', '--'),
                },
                'sla': {
                    'atendimento_exp': sla.get('percentual_atendimento', 0),
                    'atendimento_comp': sla.get('percentual_prazo_atendimento', 0),
                    'resolucao_exp': sla.get('percentual_resolucao', 0),
                    'resolucao_comp': sla.get('percentual_prazo_resolucao', 0),
                },
                'satisfacao': {
                    'csat_pct': csat.get('csat', 0),
                    'csat_total': csat.get('total_respondidas', 0),
                    'nps': nps.get('nps', '--'),
                    'ces': ces.get('descricao', '--'),
                },
            },
            'abertos_resolvidos': {
                'labels': [d.strftime('%d/%m') for d in dias_set],
                'abertos': [abertos_qs.get(d, 0) for d in dias_set],
                'resolvidos': [resolvidos_qs.get(d, 0) for d in dias_set],
            },
            'abertos_status': {
                'labels': grupos,
                'datasets': abertos_status_datasets,
            },
            'tickets_canal': tickets_por_canal(dias),
            'tickets_operador': {
                'labels': [r['operador'] for r in por_operador],
                'values': [r['total'] for r in por_operador],
            },
            'sla_suporte': sla_suporte,
            'sla_grupo': {
                'labels': grupos_sla,
                'datasets': sla_grupo_datasets,
            },
        })
    
class MonitorDataView(View):
    def get(self, request):
        from apps.insights.services import (
            monitor_abertos_resolvidos, monitor_abertos_por_status,
            monitor_tickets_canal, monitor_sla_suporte, monitor_ligacoes_efetuadas,
            monitor_fila_suporte, monitor_ligacoes_operador_suporte,
            monitor_chamados_expirados, monitor_primeira_resposta, monitor_media_historica
        )
        return JsonResponse({
            'abertos_resolvidos': monitor_abertos_resolvidos(),
            'abertos_status': monitor_abertos_por_status(),
            'tickets_canal': monitor_tickets_canal(),
            'sla_suporte': monitor_sla_suporte(),
            'fila_suporte': monitor_fila_suporte(),
            'ligacoes_suporte': monitor_ligacoes_operador_suporte(),
            'chamados_expirados': monitor_chamados_expirados(),
            'primeira_resposta': monitor_primeira_resposta(),
            'media_historica': monitor_media_historica(),
            'ligacoes_efetuadas': monitor_ligacoes_efetuadas(),

        })