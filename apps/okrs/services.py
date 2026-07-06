# apps/okrs/services.py
from collections import defaultdict
from datetime import timedelta

import numpy as np
from django.db.models import Count, Q

from apps.deskmanager.models import Chamado, PesquisaSatisfacao
from apps.relatorios.models import RelatorioColaboradores

CSAT_MAP = {
    'Péssimo': 1, 'Discordo Totalmente': 2, 'Discordo Parcialmente': 3,
    'Neutro': 4, 'Concordo Parcialmente': 5, 'Regular': 6,
    'Bom': 7, 'Concordo': 8, 'Concordo Plenamente': 9, 'Ótimo': 10,
}


def _parse_tempo(valor: str) -> timedelta | None:
    if not valor:
        return None
    s = valor.strip()
    sinal = -1 if s.startswith('-') else 1
    partes = s.replace('-', '').split(':')
    if not all(p.isdigit() for p in partes):
        return None
    h, m, sec = (list(map(int, partes)) + [0, 0, 0])[:3]
    return timedelta(hours=h, minutes=m, seconds=sec) * sinal


def _nota_csat(valor: str) -> int | None:
    v = valor.strip()
    if v.isdigit():
        n = int(v)
        return n if 0 <= n <= 10 else None
    return CSAT_MAP.get(v)


def _agrupar_por_mes(queryset, campo_data):
    por_mes = defaultdict(list)
    for obj in queryset:
        dt = getattr(obj, campo_data)
        if dt:
            por_mes[dt.strftime('%Y-%m')].append(obj)
    return por_mes


def _labels_ordenados(por_mes: dict) -> list[str]:
    return sorted(por_mes.keys())


def calcular_reabertos(date_from, date_to) -> dict:
    total_chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__date__gte=date_from,
        data_finalizacao__date__lte=date_to,
    ).count()

    registros = RelatorioColaboradores.objects.filter(
        data_criacao__gte=date_from,
        data_criacao__lte=date_to,
        reaberto='Reaberto',
    )
    codigos = list(registros.exclude(cod_chamado__isnull=True).values_list('cod_chamado', flat=True))
    total_reabertos = len(codigos)
    pct = round((total_reabertos / total_chamados) * 100, 2) if total_chamados else 0

    return {
        'total_reabertos': total_reabertos,
        'total_chamados': total_chamados,
        'pct_reabertura': pct,
    }


def calcular_fcr(date_from, date_to) -> dict:
    total_chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__date__gte=date_from,
        data_finalizacao__date__lte=date_to,
    ).exclude(nome_status='Cancelado').count()

    registros_fcr = RelatorioColaboradores.objects.filter(
        data_criacao__gte=date_from,
        data_criacao__lte=date_to,
        nome_status='Resolvido',
        first_call='S',
    ).exclude(cod_chamado__isnull=True).values_list('cod_chamado', flat=True)

    codigos = list(set(registros_fcr))
    total_fcr = len(codigos)
    pct = round((total_fcr / total_chamados) * 100, 2) if total_chamados else 0

    return {
        'total_fcr': total_fcr,
        'total_chamados': total_chamados,
        'percentual_fcr': pct,
    }


def calcular_tma_tms(date_from, date_to) -> dict:
    chamados = Chamado.objects.filter(
        nome_status__icontains='Resolvido',
        data_criacao__date__gte=date_from,
        data_criacao__date__lte=date_to,
    ).exclude(
        restante_p_atendimento__isnull=True,
    ).exclude(
        restante_s_atendimento__isnull=True,
    )

    tma_list, tms_list = [], []

    for c in chamados:
        rp = _parse_tempo(c.restante_p_atendimento)
        rs = _parse_tempo(c.restante_s_atendimento)
        if rp is None or rs is None:
            continue
        if rp.total_seconds() < 0 or rs.total_seconds() < 0:
            continue
        tms_ind = rs - rp
        if tms_ind.total_seconds() < 0 or tms_ind > timedelta(days=30):
            continue
        tma_list.append(rp.total_seconds())
        tms_list.append(tms_ind.total_seconds())

    def fmt(segundos: float) -> str:
        m = segundos / 60
        if m < 60:
            return f'{round(m)} min'
        if m < 1440:
            return f'{m / 60:.1f} h'
        return f'{m / 1440:.2f} dias'

    if not tma_list:
        return {'media_tma': 'Sem dados', 'media_tms': 'Sem dados', 'chamados_processados': 0}

    return {
        'media_tma': fmt(float(np.mean(tma_list))),
        'media_tms': fmt(float(np.mean(tms_list))),
        'chamados_processados': len(tma_list),
    }


def calcular_sla(date_from, date_to) -> dict:
    from apps.okrs.models import Metas
    chamados = Chamado.objects.filter(
        data_criacao__date__gte=date_from,
        data_criacao__date__lte=date_to,
    ).exclude(nome_status='Cancelado')

    total = chamados.count()
    prazo_atend = chamados.filter(sla_atendimento='Expirado - Tempo de Atendimento').count()
    prazo_resol = chamados.filter(sla_resolucao='Expirado - Tempo de Resolução').count()

    pct_atend = round((prazo_atend / total) * 100, 2) if total else 0
    pct_resol = round((prazo_resol / total) * 100, 2) if total else 0

    metas = Metas.objects.first()

    return {
        'total_chamados': total,
        'pct_sla_atendimento_expirado': pct_atend,
        'pct_sla_resolucao_expirado': pct_resol,
        'pct_sla_atendimento_prazo': round(100 - pct_atend, 2),
        'pct_sla_resolucao_prazo': round(100 - pct_resol, 2),
        'meta_atendimento': metas.sla_atendimento_prazo if metas else None,
        'meta_resolucao': metas.sla_resolucao_prazo if metas else None,
    }


def calcular_csat(date_from, date_to) -> dict:
    respostas = PesquisaSatisfacao.objects.filter(
        data_resposta__gte=date_from,
        data_resposta__lte=date_to,
    ).exclude(alternativa__isnull=True).exclude(alternativa='')

    notas = [_nota_csat(r.alternativa) for r in respostas]
    notas = [n for n in notas if n is not None]
    total = len(notas)
    satisfatorias = sum(1 for n in notas if n >= 7)
    csat = round((satisfatorias / total) * 100, 2) if total else 0

    return {
        'total_respondidas': total,
        'respostas_satisfatorias': satisfatorias,
        'csat': csat,
    }


def serie_mensal_sla(date_from, date_to) -> dict:
    chamados = Chamado.objects.filter(
        data_criacao__date__gte=date_from,
        data_criacao__date__lte=date_to,
    ).exclude(nome_status='Cancelado')

    por_mes = _agrupar_por_mes(chamados, 'data_criacao')
    labels, atendimento, resolucao = [], [], []

    for key in _labels_ordenados(por_mes):
        lista = por_mes[key]
        total = len(lista)
        ok_atend = sum(1 for c in lista if c.sla_atendimento not in ('Expirado - Tempo de Atendimento',))
        ok_resol = sum(1 for c in lista if c.sla_resolucao not in ('Expirado - Tempo de Resolução',))
        labels.append(key)
        atendimento.append(round((ok_atend / total) * 100, 2) if total else 0)
        resolucao.append(round((ok_resol / total) * 100, 2) if total else 0)

    return {'labels': labels, 'sla_atendimento': atendimento, 'sla_resolucao': resolucao}


def serie_mensal_fcr(date_from, date_to) -> dict:
    chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__date__gte=date_from,
        data_finalizacao__date__lte=date_to,
    ).exclude(nome_status='Cancelado')

    registros = RelatorioColaboradores.objects.filter(
        data_criacao__gte=date_from,
        data_criacao__lte=date_to,
        nome_status='Resolvido',
        first_call='S',
    ).exclude(cod_chamado__isnull=True)

    chamados_por_mes = defaultdict(set)
    for c in chamados:
        if c.data_finalizacao:
            chamados_por_mes[c.data_finalizacao.strftime('%Y-%m')].add(c.cod_chamado)

    fcr_por_mes = defaultdict(set)
    for r in registros:
        if r.data_criacao:
            fcr_por_mes[r.data_criacao.strftime('%Y-%m')].add(r.cod_chamado)

    meses = sorted(set(chamados_por_mes) | set(fcr_por_mes))
    labels, fcr_pct = [], []

    for key in meses:
        total = len(chamados_por_mes[key])
        fcr = len(fcr_por_mes.get(key, set()))
        labels.append(key)
        fcr_pct.append(round((fcr / total) * 100, 2) if total else 0)

    return {'labels': labels, 'fcr': fcr_pct}


def serie_mensal_tma_tms(date_from, date_to) -> dict:
    chamados = Chamado.objects.filter(
        nome_status__icontains='Resolvido',
        data_criacao__date__gte=date_from,
        data_criacao__date__lte=date_to,
    ).exclude(restante_p_atendimento__isnull=True).exclude(restante_s_atendimento__isnull=True)

    tma_por_mes = defaultdict(list)
    tms_por_mes = defaultdict(list)

    for c in chamados:
        rp = _parse_tempo(c.restante_p_atendimento)
        rs = _parse_tempo(c.restante_s_atendimento)
        if rp is None or rs is None:
            continue
        if rp.total_seconds() < 0 or rs.total_seconds() < 0:
            continue
        tms_ind = rs - rp
        if tms_ind.total_seconds() < 0 or tms_ind > timedelta(days=30):
            continue
        key = c.data_criacao.strftime('%Y-%m')
        tma_por_mes[key].append(rp.total_seconds())
        tms_por_mes[key].append(tms_ind.total_seconds())

    meses = sorted(set(tma_por_mes) | set(tms_por_mes))
    labels, medias_tma, medias_tms = [], [], []

    for key in meses:
        if tma_por_mes[key]:
            labels.append(key)
            medias_tma.append(round(float(np.mean(tma_por_mes[key])) / 60, 2))
            medias_tms.append(round(float(np.mean(tms_por_mes[key])) / 60, 2))

    return {'labels': labels, 'tma_min': medias_tma, 'tms_min': medias_tms}


def serie_mensal_csat(date_from, date_to) -> dict:
    respostas = PesquisaSatisfacao.objects.filter(
        data_resposta__gte=date_from,
        data_resposta__lte=date_to,
    ).exclude(alternativa__isnull=True).exclude(alternativa='')

    por_mes = defaultdict(list)
    for r in respostas:
        nota = _nota_csat(r.alternativa)
        if nota is not None and r.data_resposta:
            por_mes[r.data_resposta.strftime('%Y-%m')].append(nota)

    labels, csat_pct = [], []
    for key in sorted(por_mes):
        notas = por_mes[key]
        total = len(notas)
        sat = sum(1 for n in notas if n >= 7)
        labels.append(key)
        csat_pct.append(round((sat / total) * 100, 2) if total else 0)

    return {'labels': labels, 'csat': csat_pct}


def serie_mensal_reabertos(date_from, date_to) -> dict:
    chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__date__gte=date_from,
        data_finalizacao__date__lte=date_to,
    )
    registros = RelatorioColaboradores.objects.filter(
        data_criacao__gte=date_from,
        data_criacao__lte=date_to,
        reaberto='Reaberto',
    ).exclude(cod_chamado__isnull=True)

    chamados_por_mes = defaultdict(int)
    for c in chamados:
        if c.data_finalizacao:
            chamados_por_mes[c.data_finalizacao.strftime('%Y-%m')] += 1

    reabertos_por_mes = defaultdict(int)
    for r in registros:
        if r.data_criacao:
            reabertos_por_mes[r.data_criacao.strftime('%Y-%m')] += 1

    meses = sorted(set(chamados_por_mes) | set(reabertos_por_mes))
    labels, pct_list = [], []

    for key in meses:
        total = chamados_por_mes[key]
        reab = reabertos_por_mes.get(key, 0)
        labels.append(key)
        pct_list.append(round((reab / total) * 100, 2) if total else 0)

    return {'labels': labels, 'pct_reabertos': pct_list}


def serie_acumulada_sla(date_from, date_to) -> dict:
    serie = serie_mensal_sla(date_from, date_to)
    labels = serie['labels']
    acum_atend, acum_resol = [], []
    soma_a = soma_r = n = 0

    for a, r in zip(serie['sla_atendimento'], serie['sla_resolucao']):
        n += 1
        soma_a += a
        soma_r += r
        acum_atend.append(round(soma_a / n, 2))
        acum_resol.append(round(soma_r / n, 2))

    return {'labels': labels, 'sla_atendimento_acum': acum_atend, 'sla_resolucao_acum': acum_resol}


def serie_acumulada_fcr(date_from, date_to) -> dict:
    serie = serie_mensal_fcr(date_from, date_to)
    acum, soma, n = [], 0, 0
    for v in serie['fcr']:
        n += 1
        soma += v
        acum.append(round(soma / n, 2))
    return {'labels': serie['labels'], 'fcr_acum': acum}


def serie_acumulada_tma_tms(date_from, date_to) -> dict:
    serie = serie_mensal_tma_tms(date_from, date_to)
    acum_tma, acum_tms = [], []
    soma_tma = soma_tms = n = 0
    for tma, tms in zip(serie['tma_min'], serie['tms_min']):
        n += 1
        soma_tma += tma
        soma_tms += tms
        acum_tma.append(round(soma_tma / n, 2))
        acum_tms.append(round(soma_tms / n, 2))
    return {'labels': serie['labels'], 'tma_acum_min': acum_tma, 'tms_acum_min': acum_tms}


def serie_acumulada_csat(date_from, date_to) -> dict:
    serie = serie_mensal_csat(date_from, date_to)
    acum, soma, n = [], 0, 0
    for v in serie['csat']:
        n += 1
        soma += v
        acum.append(round(soma / n, 2))
    return {'labels': serie['labels'], 'csat_acum': acum}


def get_metas():
    from apps.okrs.models import Metas
    return Metas.objects.first()


def set_metas(data: dict):
    from apps.okrs.models import Metas
    metas, _ = Metas.objects.get_or_create(pk=1)
    campos = ['reabertos', 'fcr', 'tma', 'tms', 'tmin', 'tmax',
              'sla_atendimento_prazo', 'sla_resolucao_prazo', 'csat']
    for campo in campos:
        if campo in data:
            setattr(metas, campo, data[campo])
    metas.save()
    return metas