from datetime import datetime, timedelta, date, time
from django.db.models import Sum, Count, Min, Max, Q

from apps.deskmanager.models import Chamado, PesquisaSatisfacao
from apps.relatorios.models import RelatorioColaboradores
from apps.operadores.models import PerformanceColaboradores
from apps.eventos.models import EventosAtendentes
from apps.chamadas.models import RegistroChamadas, ChamadasDetalhes
from apps.insights.services import calcular_csat, calcular_tma_tms, fcr, reabertos, tmin_tmax, CSAT_MAP


def _periodo_operador(dias: int):
    hoje = datetime.now().date()
    if dias == 1:
        return hoje, hoje
    return hoje - timedelta(days=dias - 1), hoje


def _parse_duration(val) -> timedelta:
    if val is None: return timedelta()
    if isinstance(val, timedelta): return val
    if isinstance(val, (int, float)): return timedelta(seconds=int(val))
    if isinstance(val, str):
        s = val.strip()
        for fmt in ('%Y-%m-%d %H:%M:%S', '%H:%M:%S', '%M:%S'):
            try:
                dt = datetime.strptime(s, fmt)
                return timedelta(hours=dt.hour, minutes=dt.minute, seconds=dt.second)
            except Exception:
                continue
        try:
            return timedelta(seconds=int(float(s)))
        except Exception:
            return timedelta()
    return timedelta()


def _fmt_timedelta(td: timedelta) -> str:
    t = int(td.total_seconds())
    return f'{t//3600:02d}:{(t%3600)//60:02d}:{t%60:02d}'


def performance_colaborador(nome: str, dias: int) -> dict:
    inicio, fim = _periodo_operador(dias)
    hoje = datetime.now().date()

    ligacoes = ChamadasDetalhes.objects.filter(
        is_atendida=True,
        nome_atendente__icontains=nome,
        data__gte=inicio, data__lte=fim,
        tempo_atendimento__gte=timedelta(seconds=15),
    ).exclude(transferencia__icontains='Ramal').count()

    nao_atendidas = EventosAtendentes.objects.filter(
        nome_atendente__icontains=nome,
        evento='Chamada Não Atendida',
        data__gte=inicio, data__lte=fim,
    ).count()

    registros = PerformanceColaboradores.objects.filter(
        name__icontains=nome, data__gte=inicio, data__lte=fim
    )

    agg = registros.aggregate(
        tempo_online=Sum('tempo_online'),
        tempo_livre=Sum('tempo_livre'),
        tempo_servico=Sum('tempo_servico'),
        pimprod_refeicao=Sum('pimprod_refeicao'),
    )

    tempos = registros.exclude(tempo_medatend__isnull=True).values_list('tempo_medatend', flat=True)
    media_geral = sum(tempos) / len(tempos) if tempos else 0

    tmin = registros.aggregate(v=Min('tempo_minatend'))['v'] or 0
    tmax = registros.aggregate(v=Max('tempo_maxatend'))['v'] or 0

    # Pausas
    pausas_rows = EventosAtendentes.objects.filter(
        nome_atendente__icontains=nome,
        evento='Pausa',
        data__gte=inicio, data__lte=fim,
    ).exclude(nome_pausa='Refeicao').values('nome_pausa', 'parametro', 'duracao')

    pausa_map = {}
    dur_produtiva = dur_improdutiva = timedelta()
    cnt_prod = cnt_improd = 0

    for row in pausas_rows:
        key = (row['nome_pausa'], str(row['parametro']))
        delta = _parse_duration(row['duracao'])
        e = pausa_map.setdefault(key, {'nome_pausa': row['nome_pausa'], 'parametro': row['parametro'], 'total': 0, 'duracao': timedelta()})
        e['total'] += 1
        e['duracao'] += delta
        if str(row['parametro']) in ('3', '4', '7'):
            dur_produtiva += delta; cnt_prod += 1
        else:
            dur_improdutiva += delta; cnt_improd += 1

    pausas_detalhadas = [
        {**e, 'duracao': _fmt_timedelta(e['duracao'])}
        for e in pausa_map.values()
    ]

    return {
        'periodo': str(dias),
        'ch_atendidas': ligacoes,
        'ch_naoatendidas': nao_atendidas,
        'tempo_online': agg['tempo_online'] or 0,
        'tempo_livre': agg['tempo_livre'] or 0,
        'tempo_servico': agg['tempo_servico'] or 0,
        'pimprod_refeicao': agg['pimprod_refeicao'] or 0,
        'tempo_minatend': tmin,
        'tempo_medatend': round(media_geral, 2),
        'tempo_maxatend': tmax,
        'pausas_produtivas': cnt_prod,
        'pausas_improdutivas': cnt_improd,
        'pausas_detalhadas': pausas_detalhadas,
        'duracao_produtiva': _fmt_timedelta(dur_produtiva),
        'duracao_improdutiva': _fmt_timedelta(dur_improdutiva),
    }


def tickets_operador(nome: str, dias: int) -> dict:
    inicio, fim = _periodo_operador(dias)
    qs = Chamado.objects.filter(
        operador=nome,
        data_criacao__date__gte=inicio,
        data_criacao__date__lte=fim,
    ).values('cod_chamado', 'cod_solicitacao', 'data_criacao', 'data_finalizacao', 'nome_grupo', 'nome_status')

    return {
        'total_chamados': qs.count(),
        'chamados': [
            {**c,
             'data_criacao': c['data_criacao'].strftime('%Y-%m-%d %H:%M:%S') if c['data_criacao'] else None,
             'data_finalizacao': c['data_finalizacao'].strftime('%Y-%m-%d %H:%M:%S') if c['data_finalizacao'] else None,
             }
            for c in qs
        ],
    }


def sla_operador(nome: str, dias: int) -> dict:
    inicio = datetime.now() - timedelta(days=dias)
    qs = Chamado.objects.filter(
        operador__icontains=nome,
        data_criacao__gte=inicio,
    ).exclude(nome_status='Cancelado')

    total = qs.count()
    exp_atend = qs.filter(sla_atendimento='S').count()
    exp_resol = qs.filter(sla_resolucao='S').count()
    prazo_atend = qs.filter(sla_atendimento='N').count()
    prazo_resol = qs.filter(sla_resolucao='N').count()

    return {
        'total_chamados': total,
        'expirados_atendimento': exp_atend,
        'expirados_resolucao': exp_resol,
        'prazo_atendimento': prazo_atend,
        'prazos_resolucao': prazo_resol,
        'percentual_atendimento': round(exp_atend / total * 100, 2) if total else 0,
        'percentual_resolucao': round(exp_resol / total * 100, 2) if total else 0,
        'percentual_prazo_atendimento': round(prazo_atend / total * 100, 2) if total else 0,
        'percentual_prazo_resolucao': round(prazo_resol / total * 100, 2) if total else 0,
        'codigos_atendimento': list(qs.filter(sla_atendimento='S').values_list('cod_chamado', flat=True)),
        'codigos_resolucao': list(qs.filter(sla_resolucao='S').values_list('cod_chamado', flat=True)),
    }


def chamados_abertos_operador(nome: str, dias: int) -> dict:
    hoje = datetime.now().date()
    if dias == 1:
        qs = Chamado.objects.filter(operador=nome).exclude(nome_status__in=['Cancelado', 'Resolvido'])
    else:
        inicio = datetime.combine(hoje - timedelta(days=dias - 1), datetime.min.time())
        fim = datetime.combine(hoje, datetime.max.time())
        qs = Chamado.objects.filter(
            operador=nome,
            data_criacao__range=(inicio, fim),
        ).exclude(nome_status__in=['Cancelado', 'Resolvido'])

    return {'total_chamados': qs.count(), 'cod_chamados': list(qs.values_list('cod_chamado', flat=True))}


def chamadas_transferidas_operador(nome: str, dias: int) -> int:
    data_limite = (datetime.now() - timedelta(days=dias)).date()
    return ChamadasDetalhes.objects.filter(
        transferencia__icontains='Ramal',
        data__gte=data_limite,
        nome_atendente__icontains=nome,
    ).count()


def chamadas_efetuadas_operador(nome: str, dias: int) -> int:
    data_limite = datetime.now() - timedelta(days=dias)
    return RegistroChamadas.objects.filter(
        status='Atendida',
        data_hora__gte=data_limite,
        nome_atendente__icontains=nome,
    ).count()