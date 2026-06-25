from datetime import datetime, timedelta
import re

from django.db.models import Count
from django.utils import timezone

from apps.deskmanager.models import Chamado, Categoria
from apps.operacao.models import TipoOcorrencia


DOMINIOS_IGNORADOS = {
    'gmail', 'outlook', 'hotmail', 'yahoo', 'icloud', 'bol', 'uol',
    'live', 'aol', 'msn', 'foradeescopo', 'foradoescopo',
}


def _periodo(dias: int, date_from: str = None, date_to: str = None):
    if date_from and date_to:
        inicio = timezone.make_aware(datetime.strptime(date_from, '%Y-%m-%d'))
        fim = timezone.make_aware(
            datetime.strptime(date_to, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        )
    else:
        fim = timezone.now()
        inicio = fim - timedelta(days=dias)
    return inicio, fim


def _qs_base(inicio, fim):
    return Chamado.objects.filter(
        data_criacao__range=(inicio, fim)
    ).exclude(nome_status='Cancelado')


def top_clientes(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    emails = _qs_base(inicio, fim).exclude(
        solicitante_email__isnull=True
    ).exclude(solicitante_email='').values_list('solicitante_email', flat=True)

    contagem = {}
    for email in emails:
        if '@' not in email:
            continue
        dominio = re.sub(r'^.*@', '', email).split('.')[0].lower()
        if dominio in DOMINIOS_IGNORADOS:
            continue
        chave = dominio.upper()
        contagem[chave] = contagem.get(chave, 0) + 1

    top = sorted(contagem.items(), key=lambda x: x[1], reverse=True)[:5]
    return [{'cliente': cliente, 'total': total} for cliente, total in top]


def top_status(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    resultados = (
        _qs_base(inicio, fim)
        .exclude(nome_status__isnull=True).exclude(nome_status='')
        .values('nome_status').annotate(total=Count('id'))
        .order_by('-total')[:5]
    )
    return [{'status': r['nome_status'], 'total': r['total']} for r in resultados]


def top_grupos(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    resultados = (
        _qs_base(inicio, fim)
        .values('nome_grupo').annotate(total=Count('id'))
        .order_by('-total')[:5]
    )
    return [{'grupo': r['nome_grupo'] or 'Não informado', 'total': r['total']} for r in resultados]


def top_tipo_ocorrencia(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    mapa = dict(TipoOcorrencia.objects.values_list('codigo', 'nome'))

    resultados = (
        _qs_base(inicio, fim)
        .exclude(cod_tipo_ocorrencia__isnull=True)
        .values('cod_tipo_ocorrencia').annotate(total=Count('id'))
        .order_by('-total')
    )

    top = []
    for r in resultados:
        nome = mapa.get(r['cod_tipo_ocorrencia'])
        if nome:
            top.append({'tipo': nome, 'codigo': r['cod_tipo_ocorrencia'], 'total': r['total']})
        if len(top) == 5:
            break
    return top


def top_categoria(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    resultados = (
        _qs_base(inicio, fim)
        .exclude(cod_sub_categoria__isnull=True)
        .values('cod_sub_categoria').annotate(total=Count('id'))
        .order_by('-total')
    )

    contagem = {}
    for r in resultados:
        cat = Categoria.objects.filter(sequencia=r['cod_sub_categoria']).values_list('categoria', flat=True).first()
        if cat:
            contagem[cat] = contagem.get(cat, 0) + r['total']

    top = sorted(contagem.items(), key=lambda x: x[1], reverse=True)[:5]
    return [{'categoria': nome, 'total': total} for nome, total in top]


def top_sub_categoria(dias: int, date_from: str = None, date_to: str = None) -> list:
    inicio, fim = _periodo(dias, date_from, date_to)
    resultados = (
        _qs_base(inicio, fim)
        .exclude(cod_sub_categoria__isnull=True)
        .values('cod_sub_categoria').annotate(total=Count('id'))
        .order_by('-total')
    )

    top = []
    for r in resultados:
        sub = Categoria.objects.filter(sequencia=r['cod_sub_categoria']).values_list('sub_categoria', flat=True).first()
        if sub:
            top.append({'sub_categoria': sub, 'codigo': r['cod_sub_categoria'], 'total': r['total']})
        if len(top) == 5:
            break
    return top