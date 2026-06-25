from datetime import datetime, timedelta, date
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
import numpy as np

from apps.deskmanager.models import Chamado, PesquisaSatisfacao
from apps.relatorios.models import RelatorioColaboradores
from apps.operadores.models import PerformanceColaboradores
from apps.eventos.models import EventosAtendentes
from apps.chamadas.models import ChamadasDetalhes, RegistroChamadas


CSAT_MAP = {
    'Péssimo': 1, 'Discordo Totalmente': 2, 'Discordo Parcialmente': 3,
    'Neutro': 4, 'Concordo Parcialmente': 5, 'Regular': 6,
    'Bom': 7, 'Concordo': 8, 'Concordo Plenamente': 9, 'Ótimo': 10
}

TIPOS_SOLICITACAO = {
    '000101': 'Portal Comnect', '000071': 'Interno', '000003': 'E-mail',
    '000004': 'Telefone', '000001': 'Portal Solicitante', '000060': 'WhatsApp'
}


def _periodo(dias: int):
    hoje = datetime.now()
    return datetime.combine((hoje - timedelta(days=dias)).date(), datetime.min.time()), \
           datetime.combine(hoje.date(), datetime.max.time())


def total_chamados_criados(dias: int) -> int:
    inicio, fim = _periodo(dias)
    return Chamado.objects.filter(
        data_criacao__range=(inicio, fim)
    ).exclude(nome_status='Cancelado').count()


def total_chamados_finalizados(dias: int) -> int:
    inicio, fim = _periodo(dias)
    return Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__range=(inicio, fim),
        data_finalizacao__isnull=False
    ).count()


def chamados_em_aberto(dias: int) -> dict:
    inicio, fim = _periodo(dias)
    qs = Chamado.objects.filter(
        data_criacao__range=(inicio, fim)
    ).exclude(nome_status__in=['Cancelado', 'Resolvido'])
    return {'total': qs.count(), 'codigos': list(qs.values_list('cod_chamado', flat=True))}


def calcular_sla(dias: int) -> dict:
    inicio, fim = _periodo(dias)
    chamados = Chamado.objects.filter(
        data_criacao__range=(inicio, fim)
    ).exclude(nome_status='Cancelado')

    total = chamados.count()
    exp_atend = chamados.filter(sla_atendimento='S').count()
    exp_resol = chamados.filter(sla_resolucao='S').count()
    prazo_atend = chamados.filter(sla_atendimento='N').count()
    prazo_resol = chamados.filter(sla_resolucao='N').count()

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
        'codigos_atendimento': list(chamados.filter(sla_atendimento='S').values_list('cod_chamado', flat=True)),
        'codigos_resolucao': list(chamados.filter(sla_resolucao='S').values_list('cod_chamado', flat=True)),
        'codigos_prazo_atendimento': list(chamados.filter(sla_atendimento='N').values_list('cod_chamado', flat=True)),
        'codigos_prazo_resolucao': list(chamados.filter(sla_resolucao='N').values_list('cod_chamado', flat=True)),
    }


def _respostas_csat_unicas(dias: int, operador: str = None) -> dict:
    data_limite = (datetime.now() - timedelta(days=dias)).date()
    qs = PesquisaSatisfacao.objects.filter(
        data_resposta__gte=data_limite,
        alternativa__isnull=False
    ).exclude(alternativa='')
    if operador:
        qs = qs.filter(operador__istartswith=operador)

    respostas = {}
    for ps in qs.values('referencia_chamado', 'alternativa'):
        ref = ps['referencia_chamado']
        if ref in respostas:
            continue
        val = ps['alternativa'].strip()
        numero = int(val) if val.isdigit() and 0 <= int(val) <= 10 else CSAT_MAP.get(val)
        if numero is not None:
            respostas[ref] = numero
    return respostas


def calcular_csat(dias: int, operador: str = None) -> dict:
    respostas = _respostas_csat_unicas(dias, operador)
    total = len(respostas)
    satisfatorias = sum(1 for n in respostas.values() if n >= 7)
    return {
        'total_respondidas': total,
        'respostas_satisfatorias': satisfatorias,
        'csat': round(satisfatorias / total * 100, 2) if total else 0,
        'referencia_chamados': list(respostas.keys()),
        'referencias_satisfatorias': [r for r, n in respostas.items() if n >= 7],
    }


def calcular_nps(dias: int) -> dict:
    data_limite = (datetime.now() - timedelta(days=dias)).date()
    alternativas = PesquisaSatisfacao.objects.filter(
        data_resposta__gte=data_limite,
        alternativa__isnull=False
    ).exclude(alternativa='').values_list('alternativa', flat=True)

    notas = [CSAT_MAP.get(a.strip()) for a in alternativas if CSAT_MAP.get(a.strip())]
    total = len(notas)
    if not total:
        return {'nps': 0, 'status': 'Sem dados'}

    promotores = sum(1 for n in notas if n >= 9)
    neutros = sum(1 for n in notas if 7 <= n <= 8)
    detratores = sum(1 for n in notas if n <= 6)
    nps = max(0, round((promotores - detratores) / total * 100, 2))

    status = 'Excelente' if nps >= 75 else 'Muito bom' if nps >= 50 else 'Razoável' if nps >= 40 else 'Ruim'
    return {'nps': nps, 'status': status, 'total_respostas': total,
            'promotores': promotores, 'neutros': neutros, 'detratores': detratores}


def calcular_ces(dias: int) -> dict:
    data_limite = (datetime.now() - timedelta(days=dias)).date()
    alternativas = PesquisaSatisfacao.objects.filter(
        data_resposta__gte=data_limite,
        alternativa__isnull=False
    ).exclude(alternativa='').values_list('alternativa', flat=True)

    valores = []
    for a in alternativas:
        val = a.strip()
        n = int(val) if val.isdigit() and 0 <= int(val) <= 10 else CSAT_MAP.get(val)
        if n:
            valores.append(n)

    total = len(valores)
    if not total:
        return {'nota': 0, 'descricao': 'Sem dados', 'total_respostas_ces': 0, 'ces_percentual': 0.0}

    ces_final = sum(valores) / total
    ces_pct = round(ces_final / 10 * 100, 2)

    if ces_pct < 33.3:
        nota, desc = 1, 'Alto esforço'
    elif ces_pct < 50:
        nota, desc = 3, 'Alto esforço'
    elif ces_pct < 66.7:
        nota, desc = 4, 'Esforço moderado'
    elif ces_pct < 83:
        nota, desc = 5, 'Esforço moderado'
    elif ces_pct < 92:
        nota, desc = 6, 'Baixo esforço'
    else:
        nota, desc = 7, 'Baixo esforço'

    return {'nota': nota, 'descricao': desc, 'total_respostas_ces': total, 'ces_percentual': ces_pct}


def calcular_tma_tms(dias: int, operador: str = None) -> dict:
    inicio, _ = _periodo(dias)
    qs = Chamado.objects.filter(
        data_criacao__gte=inicio,
        nome_status__icontains='Resolvido',
        restante_p_atendimento__isnull=False,
        restante_s_atendimento__isnull=False,
    )
    if operador:
        qs = qs.filter(operador=operador)

    tma_list, tms_list = [], []
    for c in qs:
        try:
            def parse_restante(val):
                val = val.strip()
                sinal = -1 if val.startswith('-') else 1
                partes = val.replace('-', '').split(':')
                h, m, s = (list(map(int, partes)) + [0, 0, 0])[:3]
                return timedelta(hours=h, minutes=m, seconds=s) * sinal

            rp = parse_restante(c.restante_p_atendimento)
            rs = parse_restante(c.restante_s_atendimento)

            if rp.total_seconds() < 0 or rs.total_seconds() < 0:
                continue
            tms = rs - rp
            if tms.total_seconds() < 0 or tms > timedelta(days=30):
                continue

            tma_list.append(rp.total_seconds())
            tms_list.append(tms.total_seconds())
        except Exception:
            continue

    if not tma_list:
        return {'media_tma': 'Sem dados', 'mediana_tma': 'Sem dados',
                'media_tms': 'Sem dados', 'mediana_tms': 'Sem dados', 'chamados_processados': 0}

    def fmt(minutos):
        if minutos < 60: return f'{round(minutos)} min'
        if minutos < 1440: return f'{minutos/60:.1f} h'
        return f'{minutos/1440:.2f} dias'

    tma_arr = np.array(tma_list)
    tms_arr = np.array(tms_list)

    return {
        'media_tma': fmt(np.mean(tma_arr) / 60),
        'mediana_tma': fmt(np.median(tma_arr) / 60),
        'media_tms': fmt(np.mean(tms_arr) / 60),
        'mediana_tms': fmt(np.median(tms_arr) / 60),
        'chamados_processados': len(tma_list),
    }


def fcr(dias: int, operador: str = None) -> dict:
    inicio, fim = _periodo(dias)
    qs = RelatorioColaboradores.objects.filter(
        nome_status='Resolvido', data_criacao__gte=inicio.date()
    )
    if operador:
        qs = qs.filter(operador__iexact=operador)

    total_chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__range=(inicio, fim),
        data_finalizacao__isnull=False
    )
    if operador:
        total_chamados = total_chamados.filter(operador=operador)
    total = total_chamados.count()

    fcr_items = [r for r in qs if r.first_call == 'S']
    codigos = [r.cod_chamado for r in fcr_items if r.cod_chamado]

    return {
        'total_fcr': len(codigos),
        'percentual_fcr': round(len(codigos) / total * 100, 2) if total else 0,
        'cod_chamados': codigos,
        'total_chamados': total,
    }


def reabertos(dias: int, operador: str = None) -> dict:
    inicio, fim = _periodo(dias)
    qs = RelatorioColaboradores.objects.filter(data_criacao__gte=inicio.date())
    if operador:
        qs = qs.filter(operador__iexact=operador)

    total_chamados = Chamado.objects.filter(
        nome_status='Resolvido',
        data_finalizacao__range=(inicio, fim),
        data_finalizacao__isnull=False
    )
    if operador:
        total_chamados = total_chamados.filter(operador=operador)

    reab = [r for r in qs if r.reaberto == 'Reaberto']
    codigos = [r.cod_chamado for r in reab if r.cod_chamado]
    return {'total_reabertos': len(codigos), 'cod_chamados': codigos, 'total_chamados': total_chamados.count()}


def ligacoes_atendidas(dias: int) -> int:
    hoje = datetime.now().date()
    inicio = hoje - timedelta(days=dias)
    return ChamadasDetalhes.objects.filter(
        is_atendida=True,
        data__gte=inicio,
        data__lte=hoje,
        tempo_atendimento__gte=timedelta(seconds=15),
    ).count()


def ligacoes_perdidas(dias: int) -> int:
    hoje = datetime.now().date()
    inicio = hoje - timedelta(days=dias)
    return EventosAtendentes.objects.filter(
        evento='Chamada Não Atendida',
        data__gte=inicio,
        data__lte=hoje,
    ).count()


def chamadas_efetuadas(dias: int) -> int:
    data_limite = datetime.now() - timedelta(days=dias)
    return RegistroChamadas.objects.filter(status='Atendida', data_hora__gte=data_limite).count()


def chamadas_transferidas(dias: int) -> int:
    data_limite = (datetime.now() - timedelta(days=dias)).date()
    return ChamadasDetalhes.objects.filter(
        transferencia__icontains='Ramal',
        data__gte=data_limite,
    ).count()


def tickets_por_canal(dias: int) -> dict:
    data_limite = datetime.now() - timedelta(days=dias)
    hoje = datetime.now().date()
    lista_dias = [data_limite.date() + timedelta(days=i)
                  for i in range((hoje - data_limite.date()).days + 1)]

    resultados = (
        Chamado.objects
        .filter(cod_solicitacao__in=TIPOS_SOLICITACAO, data_criacao__gte=data_limite)
        .exclude(nome_status='Cancelado')
        .annotate(dia=TruncDate('data_criacao'))
        .values('cod_solicitacao', 'dia')
        .annotate(total=Count('id'))
    )

    agrupado = {cod: {} for cod in TIPOS_SOLICITACAO}
    for r in resultados:
        agrupado[r['cod_solicitacao']][r['dia']] = r['total']

    cores = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']
    datasets = [
        {
            'label': TIPOS_SOLICITACAO[cod],
            'data': [agrupado[cod].get(d, 0) for d in lista_dias],
            'backgroundColor': cores[i], 'borderColor': cores[i],
        }
        for i, cod in enumerate(TIPOS_SOLICITACAO)
    ]

    return {
        'labels': [d.strftime('%d/%m') for d in lista_dias],
        'datasets': datasets,
    }


def tmin_tmax(dias: int, operador: str = None) -> dict:
    hoje = datetime.now().date()
    inicio = hoje - timedelta(days=dias)
    qs = PerformanceColaboradores.objects.filter(data__gte=inicio, data__lte=hoje)
    if operador:
        qs = qs.filter(name__icontains=operador)

    agg = qs.filter(tempo_minatend__gt=0).aggregate(
        total_min=Sum('tempo_minatend'), count_min=Count('id')
    )
    agg2 = qs.filter(tempo_maxatend__gt=0).aggregate(
        total_max=Sum('tempo_maxatend'), count_max=Count('id')
    )

    total_min = (agg['total_min'] or 0) / 60
    total_max = (agg2['total_max'] or 0) / 60
    count_min = agg['count_min'] or 0
    count_max = agg2['count_max'] or 0

    def fmt(minutos):
        if minutos < 60: return f'{round(minutos)} min'
        if minutos < 1440: return f'{minutos/60:.1f} h'
        return f'{minutos/1440:.2f} dias'

    return {
        'tmin_total': fmt(total_min), 'tmax_total': fmt(total_max),
        'tmin_media': fmt(total_min / count_min if count_min else 0),
        'tmax_media': fmt(total_max / count_max if count_max else 0),
    }


def get_operadores() -> list:
    excluir = ['Fabio', 'API', 'Caio', 'Paulo', 'Maria Luiza', 'Alexandre', 'Suporte', 'Reinaldo']
    return list(
        Chamado.objects
        .exclude(operador__in=excluir)
        .exclude(operador__isnull=True)
        .exclude(operador='')
        .values_list('operador', flat=True)
        .distinct()
        .order_by('operador')
    )


def get_grupos() -> list:
    return list(
        Chamado.objects
        .filter(nome_grupo__isnull=False)
        .exclude(nome_grupo__iregex=r'n1|n2|CSM')
        .values_list('nome_grupo', flat=True)
        .distinct()
    )