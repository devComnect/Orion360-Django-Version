from datetime import datetime, timedelta
from django.db.models import Sum
from django.db.models.functions import ExtractHour
from django.utils import timezone

from apps.filas.models import FilaSuporte, FilaVyrtos
from apps.delgrande.client import delgrande_client


def _snapshot_e_historico_hora(model, queue_id: int) -> dict:
    response = delgrande_client.get_queue_status(queue_id)
    status = response.get('result', {}).get('status', {})

    if not status:
        return {'error': 'Sem dados da fila'}

    completadas = status.get('completed', 0)
    abandonadas = status.get('abandoned', 0)
    transbordo = status.get('exitwithkey', 0)
    recebidas = completadas + abandonadas + transbordo

    model.objects.all().delete()
    model.objects.create(
        numero=status.get('number'),
        nome=status.get('name'),
        tipo=status.get('type'),
        chamadas_completadas=completadas,
        chamadas_abandonadas=abandonadas,
        transbordo=transbordo,
        chamadas_recebidas=recebidas,
        tempo_espera=status.get('holdtime'),
        tempo_fala=status.get('talktime'),
        nivel_servico=status.get('servicelevelperf'),
        data=datetime.now(),
    )

    hoje = datetime.now().date()
    inicio = datetime.combine(hoje, datetime.min.time())
    fim = inicio + timedelta(days=1)

    horas = list(range(24))

    comp_hora = dict(
        model.objects.filter(data__range=(inicio, fim))
        .annotate(hora=ExtractHour('data'))
        .values('hora')
        .annotate(total=Sum('chamadas_completadas'))
        .values_list('hora', 'total')
    )

    perd_hora = {}
    for row in (
        model.objects.filter(data__range=(inicio, fim))
        .annotate(hora=ExtractHour('data'))
        .values('hora')
        .annotate(
            total_ab=Sum('chamadas_abandonadas'),
            total_tr=Sum('transbordo'),
        )
    ):
        perd_hora[row['hora']] = (row['total_ab'] or 0) + (row['total_tr'] or 0)

    return {
        'snapshot': {
            'completadas': completadas, 'abandonadas': abandonadas,
            'transbordo': transbordo, 'recebidas': recebidas,
            'tempo_espera': status.get('holdtime'),
            'tempo_fala': status.get('talktime'),
            'nivel_servico': status.get('servicelevelperf'),
        },
        'labels': [f'{h:02d}:00' for h in horas],
        'completadas_hora': [comp_hora.get(h, 0) for h in horas],
        'perdidas_hora': [perd_hora.get(h, 0) for h in horas],
        'data_referencia': hoje.strftime('%d/%m/%Y'),
    }


def fila_suporte() -> dict:
    return _snapshot_e_historico_hora(FilaSuporte, queue_id=1)


def fila_vyrtos() -> dict:
    return _snapshot_e_historico_hora(FilaVyrtos, queue_id=10)


def agentes_online() -> list:
    response = delgrande_client.get_queue_status(1)
    status = response.get('result', {}).get('status', {})
    members = status.get('members', [])
    now_ts = int(datetime.now().timestamp())

    return [
        {
            'agentNumber': m.get('agentNumber'),
            'tempo_online': now_ts - m.get('entryTime', now_ts),
            'em_pausa': m.get('penalty', 0) > 0,
            'motivo_pausa': m.get('pause_reason') if m.get('penalty', 0) > 0 else None,
        }
        for m in members
    ]