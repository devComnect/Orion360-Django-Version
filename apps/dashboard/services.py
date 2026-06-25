from datetime import datetime, timedelta
from django.db.models import Sum, Count
from django.db.models.functions import ExtractHour

from apps.deskmanager.models import Chamado
from apps.operadores.models import PerformanceColaboradores, DesempenhoAtendenteVyrtos


def sla_andamento_suporte() -> dict:
    chamados = Chamado.objects.filter(
        nome_grupo__icontains='SUPORTE'
    ).exclude(nome_status__in=['Resolvido', 'Cancelado'])
    return _calcular_sla_buckets(chamados)


def sla_andamento_grupos() -> dict:
    chamados = Chamado.objects.filter(
        nome_prioridade__in=['1 - Crítica', '2 - Alta', '3 - Média']
    ).exclude(nome_status__in=['Resolvido', 'Cancelado']).filter(
        nome_grupo__iregex=r'DEV|INFOSEC|CSM|NOC'
    )
    return _calcular_sla_buckets(chamados)


def _calcular_sla_buckets(queryset) -> dict:
    s1_exp = s1_urg = s1_atencao = s1_normal = 0
    s2_exp = s2_urg = s2_atencao = s2_normal = 0
    c_s1_exp = []; c_s1_urg = []; c_s1_atencao = []; c_s1_normal = []
    c_s2_exp = []; c_s2_urg = []; c_s2_atencao = []; c_s2_normal = []

    for c in queryset:
        cod = c.cod_chamado
        s1 = (c.status_sla_atendimento or '').strip()
        s2 = (c.status_sla_resolucao or '').strip()

        if s1.startswith('Expirado'):
            s1_exp += 1; c_s1_exp.append(cod)
        elif s1 == 'Urgente':
            s1_urg += 1; c_s1_urg.append(cod)
        elif s1 == 'Atenção':
            s1_atencao += 1; c_s1_atencao.append(cod)
        elif s1 == 'Normal':
            s1_normal += 1; c_s1_normal.append(cod)

        if s2.startswith('Expirado'):
            s2_exp += 1; c_s2_exp.append(cod)
        elif s2 == 'Urgente':
            s2_urg += 1; c_s2_urg.append(cod)
        elif s2 == 'Atenção':
            s2_atencao += 1; c_s2_atencao.append(cod)
        elif s2 == 'Normal':
            s2_normal += 1; c_s2_normal.append(cod)

    return {
        'sla1_expirado': s1_exp, 'sla1_urgente': s1_urg,
        'sla1_quase_estourando': s1_atencao, 'sla1_nao_expirado': s1_normal,
        'sla2_expirado': s2_exp, 'sla2_urgente': s2_urg,
        'sla2_quase_estourando': s2_atencao, 'sla2_nao_expirado': s2_normal,
        'total': queryset.count(),
        'codigos_sla1_expirado': c_s1_exp, 'codigos_sla1_urgente': c_s1_urg,
        'codigos_sla1_critico': c_s1_atencao, 'codigos_sla1_normal': c_s1_normal,
        'codigos_sla2_expirado': c_s2_exp, 'codigos_sla2_urgente': c_s2_urg,
        'codigos_sla2_critico': c_s2_atencao, 'codigos_sla2_normal': c_s2_normal,
    }


def chamados_por_grupo_mes_atual() -> dict:
    hoje = datetime.now()
    resultados = (
        Chamado.objects
        .filter(data_criacao__year=hoje.year, data_criacao__month=hoje.month)
        .values('nome_grupo')
        .annotate(total=Count('id'))
        .order_by('-total')
    )
    return {
        'labels': [r['nome_grupo'] or 'Sem Grupo' for r in resultados],
        'dados': [r['total'] for r in resultados],
        'mes_referencia': f'{hoje.month}/{hoje.year}',
    }


def abertos_vs_resolvidos_hoje() -> dict:
    hoje = datetime.now().date()
    inicio = datetime.combine(hoje, datetime.min.time())
    fim = datetime.combine(hoje, datetime.max.time())

    abertos = dict(
        Chamado.objects
        .filter(data_criacao__range=(inicio, fim))
        .annotate(hora=ExtractHour('data_criacao'))
        .values('hora')
        .annotate(total=Count('id'))
        .values_list('hora', 'total')
    )
    resolvidos = dict(
        Chamado.objects
        .filter(data_finalizacao__range=(inicio, fim), nome_status='Resolvido')
        .annotate(hora=ExtractHour('data_finalizacao'))
        .values('hora')
        .annotate(total=Count('id'))
        .values_list('hora', 'total')
    )

    horas = list(range(24))
    return {
        'labels': [f'{h:02d}:00' for h in horas],
        'abertos': [abertos.get(h, 0) for h in horas],
        'resolvidos': [resolvidos.get(h, 0) for h in horas],
        'total_abertos': sum(abertos.values()),
        'total_resolvidos': sum(resolvidos.values()),
    }


def desempenho_atendentes_hoje() -> list:
    hoje = datetime.now().date()
    return list(
        PerformanceColaboradores.objects
        .filter(data=hoje)
        .values('name')
        .annotate(total=Sum('ch_atendidas'))
        .order_by('-total')
    )


def desempenho_vyrtos_hoje() -> list:
    hoje = datetime.now().date()
    return list(
        DesempenhoAtendenteVyrtos.objects
        .filter(data=hoje)
        .values('name')
        .annotate(total=Sum('ch_atendidas'))
        .order_by('-total')
    )