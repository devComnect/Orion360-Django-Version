from datetime import datetime, timedelta, date
from django.utils import timezone as django_timezone
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
import numpy as np
import re
from apps.deskmanager.models import Chamado, PesquisaSatisfacao
from apps.relatorios.models import RelatorioColaboradores
from apps.operadores.models import PerformanceColaboradores, Operador
from apps.eventos.models import EventosAtendentes
from apps.chamadas.models import ChamadasDetalhes, RegistroChamadas
from apps.operadores.models import DesempenhoAtendenteVyrtos
from django.db.models.functions import TruncHour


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


def _hoje_range():
    hoje = datetime.now().date()
    return (
        datetime.combine(hoje, datetime.min.time()),
        datetime.combine(hoje, datetime.max.time()),
    )

HORAS_EXPEDIENTE = list(range(7, 23))  # 7h às 22h

def monitor_media_historica() -> dict:
    hoje = datetime.now().date()
    inicio = datetime.combine(hoje - timedelta(days=90), datetime.min.time())
    fim = datetime.combine(hoje - timedelta(days=1), datetime.max.time())
    dias_periodo = 90

    abertos_raw = (
        Chamado.objects.filter(data_criacao__range=(inicio, fim), data_criacao__hour__in=HORAS_EXPEDIENTE)
        .exclude(nome_status='Cancelado')
        .annotate(hora=TruncHour('data_criacao'))
        .values('hora').annotate(total=Count('id'))
        .values_list('hora', 'total')
    )
    resolvidos_raw = (
        Chamado.objects.filter(data_finalizacao__range=(inicio, fim), data_finalizacao__hour__in=HORAS_EXPEDIENTE, nome_status='Resolvido')
        .annotate(hora=TruncHour('data_finalizacao'))
        .values('hora').annotate(total=Count('id'))
        .values_list('hora', 'total')
    )

    abertos_soma = {}
    for h, total in abertos_raw:
        hora = h.hour if hasattr(h, 'hour') else h
        abertos_soma[hora] = abertos_soma.get(hora, 0) + total

    resolvidos_soma = {}
    for h, total in resolvidos_raw:
        hora = h.hour if hasattr(h, 'hour') else h
        resolvidos_soma[hora] = resolvidos_soma.get(hora, 0) + total

    horas = list(range(24))
    return {
        'abertos_media': [round(abertos_soma.get(h, 0) / dias_periodo, 1) if h in HORAS_EXPEDIENTE else None for h in horas],
        'resolvidos_media': [round(resolvidos_soma.get(h, 0) / dias_periodo, 1) if h in HORAS_EXPEDIENTE else None for h in horas],
    }

def monitor_abertos_resolvidos() -> dict:
    inicio, fim = _hoje_range()
    horas = list(range(24))

    abertos = dict(
        Chamado.objects.filter(data_criacao__range=(inicio, fim))
        .exclude(nome_status='Cancelado')
        .annotate(hora=TruncHour('data_criacao'))
        .values('hora').annotate(total=Count('id'))
        .values_list('hora', 'total')
    )
    resolvidos = dict(
        Chamado.objects.filter(data_finalizacao__range=(inicio, fim), nome_status='Resolvido')
        .annotate(hora=TruncHour('data_finalizacao'))
        .values('hora').annotate(total=Count('id'))
        .values_list('hora', 'total')
    )

    abertos_norm = {h.hour if hasattr(h, 'hour') else h: v for h, v in abertos.items()}
    resolvidos_norm = {h.hour if hasattr(h, 'hour') else h: v for h, v in resolvidos.items()}

    return {
        'labels': [f'{h:02d}:00' for h in horas],
        'abertos': [abertos_norm.get(h, 0) for h in horas],
        'resolvidos': [resolvidos_norm.get(h, 0) for h in horas],
        'resumo': {
            'total_abertos': sum(abertos_norm.values()),
            'total_resolvidos': sum(resolvidos_norm.values()),
        },
    }


def monitor_abertos_por_status() -> dict:
    STATUS_ABERTOS = ['Andamento', 'Aguardando Aprovação', 'Aguardando Terceiros', 'Aguardando Cliente']
    STATUS_COLORS = {
        'Andamento': '#facc15',
        'Aguardando Aprovação': '#a78bfa',
        'Aguardando Terceiros': '#60a5fa',
        'Aguardando Cliente': '#34d399',
    }

    operadores_suporte = list(Operador.objects.filter(fila=1, ativo=True).values_list('nome', flat=True))

    raw = (
        Chamado.objects.filter(nome_status__in=STATUS_ABERTOS, operador__in=operadores_suporte)
        .values('operador', 'nome_status')
        .annotate(total=Count('id'))
    )

    agrupado = {op: {s: 0 for s in STATUS_ABERTOS} for op in operadores_suporte}
    for r in raw:
        if r['operador'] in agrupado:
            agrupado[r['operador']][r['nome_status']] = r['total']

    operadores_com_dados = [op for op in operadores_suporte if sum(agrupado[op].values()) > 0]
    operadores_com_dados.sort(key=lambda op: sum(agrupado[op].values()), reverse=True)

    total_abertos = sum(sum(s.values()) for s in agrupado.values())

    return {
        'labels': operadores_com_dados,
        'total': total_abertos,
        'datasets': [
            {
                'label': status,
                'data': [agrupado[op][status] for op in operadores_com_dados],
                'backgroundColor': STATUS_COLORS[status],
            }
            for status in STATUS_ABERTOS
        ],
    }

def monitor_tickets_canal() -> dict:
    inicio, fim = _hoje_range()
    horas = list(range(24))

    TIPOS = {
        '000101': 'Portal Comnect', '000071': 'Interno', '000003': 'E-mail',
        '000004': 'Telefone', '000001': 'Portal Solicitante', '000060': 'WhatsApp',
    }
    CORES = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']

    raw = (
        Chamado.objects.filter(cod_solicitacao__in=TIPOS, data_criacao__range=(inicio, fim))
        .exclude(nome_status='Cancelado')
        .annotate(hora=TruncHour('data_criacao'))
        .values('cod_solicitacao', 'hora')
        .annotate(total=Count('id'))
    )

    agrupado = {cod: {} for cod in TIPOS}
    for r in raw:
        h = r['hora'].hour if hasattr(r['hora'], 'hour') else r['hora']
        agrupado[r['cod_solicitacao']][h] = r['total']

    return {
        'labels': [f'{h:02d}h' for h in horas],
        'datasets': [
            {
                'label': TIPOS[cod],
                'data': [agrupado[cod].get(h, 0) for h in horas],
                'backgroundColor': CORES[i],
                'borderColor': CORES[i],
            }
            for i, cod in enumerate(TIPOS)
        ],
    }


def _sla_distribuicao_andamento(filtro_grupo_q) -> dict:
    chamados = Chamado.objects.filter(filtro_grupo_q).exclude(
        nome_status__in=['Resolvido', 'Cancelado']
    ).exclude(nome_prioridade__in=['5 - Planejada', '4 - Baixa'])

    result = {'sla1': {}, 'sla2': {}, 'total': chamados.count()}
    for key in ('expirado', 'urgente', 'atencao', 'normal'):
        result['sla1'][key] = 0
        result['sla2'][key] = 0

    for c in chamados.values('cod_chamado', 'status_sla_atendimento', 'status_sla_resolucao'):
        for sla_key, field in (('sla1', 'status_sla_atendimento'), ('sla2', 'status_sla_resolucao')):
            val = (c[field] or '').strip()
            if val.startswith('Expirado'):
                result[sla_key]['expirado'] += 1
            elif val == 'Urgente':
                result[sla_key]['urgente'] += 1
            elif val == 'Atenção':
                result[sla_key]['atencao'] += 1
            elif val == 'Normal':
                result[sla_key]['normal'] += 1

    return result


def monitor_sla_suporte() -> dict:
    from django.db.models import Q
    operadores_suporte = Operador.objects.filter(fila=1, ativo=True).values_list('nome', flat=True)
    return _sla_distribuicao_andamento(Q(operador__in=list(operadores_suporte)))


def monitor_fila_comnect() -> dict:
    hoje = datetime.now().date()
    completadas = ChamadasDetalhes.objects.filter(
        is_atendida=True,
        data=hoje,
        tempo_atendimento__gte=timedelta(seconds=15),
    ).count()
    perdidas = EventosAtendentes.objects.filter(
        evento='Chamada Não Atendida',
        data=hoje,
    ).count()
    return {'completadas': completadas, 'perdidas': perdidas}


def monitor_fila_vyrtos() -> dict:
    hoje = datetime.now().date()
    completadas = DesempenhoAtendenteVyrtos.objects.filter(
        data=hoje,
    ).aggregate(total=Sum('ch_atendidas'))['total'] or 0
    perdidas = DesempenhoAtendenteVyrtos.objects.filter(
        data=hoje,
    ).aggregate(total=Sum('ch_naoatendidas'))['total'] or 0
    return {'completadas': completadas, 'perdidas': perdidas}

def monitor_fila_suporte() -> dict:
    comnect = monitor_fila_comnect()
    vyrtos = monitor_fila_vyrtos()
    return {
        'completadas': comnect['completadas'] + vyrtos['completadas'],
        'perdidas': comnect['perdidas'] + vyrtos['perdidas'],
        'comnect': comnect,
        'vyrtos': vyrtos,
    }


def monitor_ligacoes_operador_suporte() -> dict:
    hoje = datetime.now().date()

    comnect_raw = dict(
        PerformanceColaboradores.objects.filter(data=hoje)
        .values('name').annotate(total=Sum('ch_atendidas'))
        .values_list('name', 'total')
    )
    vyrtos_raw = dict(
        DesempenhoAtendenteVyrtos.objects.filter(data=hoje)
        .values('name').annotate(total=Sum('ch_atendidas'))
        .values_list('name', 'total')
    )

    operadores = sorted(set(comnect_raw) | set(vyrtos_raw))
    totais = {op: comnect_raw.get(op, 0) + vyrtos_raw.get(op, 0) for op in operadores}
    operadores.sort(key=lambda op: totais[op], reverse=True)

    return {
        'labels': operadores,
        'comnect': [comnect_raw.get(op, 0) for op in operadores],
        'vyrtos': [vyrtos_raw.get(op, 0) for op in operadores],
    }



def _parse_sla_restante(valor: str):
    if not valor:
        return None
    m = re.match(r'^(-?)(\d+):(\d{2}):(\d{2})$', valor.strip())
    if not m:
        return None
    sinal, h, mi, s = m.groups()
    delta = timedelta(hours=int(h), minutes=int(mi), seconds=int(s))
    return -delta if sinal == '-' else delta


def monitor_ligacoes_efetuadas() -> dict:
    hoje = datetime.now().date()
    registros = RegistroChamadas.objects.filter(
        data_hora__date=hoje,
        status='Atendida',
    ).values_list('tempo_atendimento', flat=True)

    total = sum(
        1 for t in registros
        if (d := _parse_sla_restante(t)) is not None and d >= timedelta(seconds=15)
    )
    return {'total': total}

def _formatar_idade(delta: timedelta) -> str:
    total_min = int(delta.total_seconds() // 60)
    dias, resto = divmod(total_min, 1440)
    horas, minutos = divmod(resto, 60)
    if dias > 0:
        return f'{dias}d {horas}h {minutos}m'
    if horas > 0:
        return f'{horas}h {minutos}m'
    return f'{minutos}m'


def monitor_chamados_expirados(limite_lista=8) -> dict:
    agora = django_timezone.now()
    operadores_suporte = Operador.objects.filter(fila=1, ativo=True).values_list('nome', flat=True)

    chamados = (
        Chamado.objects.exclude(nome_status__in=['Resolvido', 'Cancelado'])
        .filter(status_sla_resolucao__startswith='Expirado')
        .filter(operador__in=list(operadores_suporte))
        .order_by('data_criacao')
        .values('cod_chamado', 'data_criacao')
    )

    lista_completa = [
        {'cod_chamado': c['cod_chamado'], 'idade': _formatar_idade(agora - c['data_criacao'])}
        for c in chamados
    ]

    return {
        'total': len(lista_completa),
        'lista': lista_completa[:limite_lista],
    }

def monitor_primeira_resposta(limite_lista=40) -> dict:
    operadores_suporte = Operador.objects.filter(fila=1, ativo=True).values_list('nome', flat=True)

    chamados = (
        Chamado.objects.exclude(nome_status__in=['Resolvido', 'Cancelado'])
        .filter(operador__in=list(operadores_suporte))
        .values('cod_chamado', 'operador', 'status_sla_atendimento')
    )

    contagem = {'aceitavel': 0, 'ruim': 0, 'pessimo': 0}
    lista = []
    PESO = {'pessimo': 0, 'ruim': 1, 'aceitavel': 2}

    for c in chamados:
        status = (c['status_sla_atendimento'] or '').strip()
        if status == 'Normal':
            bucket = 'aceitavel'
        elif status == 'Atenção':
            bucket = 'ruim'
        elif status == 'Urgente' or status.startswith('Expirado'):
            bucket = 'pessimo'
        else:
            continue
        contagem[bucket] += 1
        lista.append({'cod_chamado': c['cod_chamado'], 'operador': c['operador'], 'status': status, 'bucket': bucket})

    lista.sort(key=lambda x: PESO[x['bucket']])

    total = sum(contagem.values())
    label = max(contagem, key=contagem.get) if total else 'sem_dados'

    return {'label': label, 'contagem': contagem, 'total': total, 'lista': lista[:limite_lista]}

