import json
import logging
from datetime import datetime, timedelta, date
from django.utils import timezone
from apps.delgrande.client import delgrande_client
from apps.operadores.models import Operador
from apps.operadores.models import PerformanceColaboradores, DesempenhoAtendenteVyrtos
from apps.eventos.models import EventosAtendentes
from apps.chamadas.models import RegistroChamadas, ChamadasDetalhes

logger = logging.getLogger(__name__)


def _gerar_intervalos(data_inicio: date, data_fim: date, tamanho: int = 15):
    atual = data_inicio
    while atual <= data_fim:
        fim = min(atual + timedelta(days=tamanho - 1), data_fim)
        yield atual, fim
        atual = fim + timedelta(days=1)


def _parse_date(valor: str) -> date | None:
    if not valor or str(valor).strip() in ["-", ""]:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(valor, fmt).date()
        except ValueError:
            continue
    return None

def _parse_datetime(valor: str) -> datetime | None:
    if not valor or str(valor).strip() in ["-", ""]:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            naive = datetime.strptime(valor, fmt)
            return timezone.make_aware(naive)
        except ValueError:
            continue
    return None


def _parse_timedelta(valor: str) -> timedelta | None:
    if not valor or str(valor).strip() in ["-", ""]:
        return None
    try:
        h, m, s = map(int, valor.split(":"))
        return timedelta(hours=h, minutes=m, seconds=s)
    except Exception:
        return None


def _base_params(operador_id: int, fila: int, inicio: date, fim: date, offset: int) -> dict:
    return {
        "initial_date": inicio.strftime("%Y-%m-%d"),
        "final_date": fim.strftime("%Y-%m-%d"),
        "initial_hour": "00:00:00",
        "final_hour": "23:59:59",
        "fixed": 0,
        "week": [],
        "agents": [operador_id],
        "queues": [fila],
        "options": {"sort": {"data": 1}, "offset": offset, "count": 1000},
        "conf": {},
    }


def importar_performance_colaboradores():
    hoje = datetime.now().date()
    inicio = hoje - timedelta(days=1)
    operadores = Operador.objects.filter(ativo=True, fila=1)
    total = 0

    for op in operadores:
        logger.info("[performance] Processando %s (id=%s)", op.nome, op.operador_id)
        offset = 0
        while True:
            params = _base_params(op.operador_id, 1, inicio, hoje, offset)
            response = delgrande_client.get_attendants_performance(params)
            dados = response.get("result", {}).get("data", [])

            if not dados:
                break

            for item in dados:
                try:
                    data_raw = item["data"].split("T")[0] if "T" in item["data"] else item["data"]
                    data_registro = datetime.strptime(data_raw, "%Y-%m-%d").date()

                    PerformanceColaboradores.objects.update_or_create(
                        operador_id=op.operador_id,
                        data=data_registro,
                        defaults={
                            "name": op.nome,
                            "ch_atendidas": item.get("ch_atendidas", 0),
                            "ch_naoatendidas": item.get("ch_naoatendidas", 0),
                            "tempo_online": item.get("tempo_online", 0),
                            "tempo_livre": item.get("tempo_livre", 0),
                            "tempo_servico": item.get("tempo_servico", 0),
                            "pimprod_refeicao": item.get("pimprod_Refeicao_2", 0),
                            "pimprod_toalete": item.get("pimprod_Toalete_1", 0),
                            "pimprod_lanche": item.get("pimprod_Lanche_5", 0),
                            "pimprod_pessoal": item.get("pimprod_Pessoal_6", 0),
                            "tempo_minatend": item.get("tempo_minatend"),
                            "tempo_medatend": item.get("tempo_medatend"),
                            "tempo_maxatend": item.get("tempo_maxatend"),
                        },
                    )
                    total += 1
                except Exception:
                    logger.exception("[performance] Erro em %s item=%s", op.nome, item.get("data"))

            offset += 1000

    logger.info("[performance] %d registros processados.", total)
    return total


def importar_desempenho_vyrtos():
    hoje = datetime.now().date()
    inicio = hoje - timedelta(days=2)
    operadores = Operador.objects.filter(ativo=True, fila=10)
    total = 0

    for op in operadores:
        offset = 0
        while True:
            params = _base_params(op.operador_id, 10, inicio, hoje, offset)
            response = delgrande_client.get_attendants_performance(params)
            dados = response.get("result", {}).get("data", [])

            if not dados:
                break

            for item in dados:
                try:
                    data_str = item.get("data")
                    if not data_str:
                        continue
                    data_registro = datetime.strptime(data_str, "%Y-%m-%d").date()

                    exists = DesempenhoAtendenteVyrtos.objects.filter(
                        operador_id=op.operador_id, data=data_registro
                    ).exists()

                    if not exists:
                        DesempenhoAtendenteVyrtos.objects.create(
                            name=op.nome,
                            operador_id=op.operador_id,
                            data=data_registro,
                            ch_atendidas=item.get("ch_atendidas", 0),
                            ch_naoatendidas=item.get("ch_naoatendidas", 0),
                            tempo_online=item.get("tempo_online", 0),
                            tempo_livre=item.get("tempo_livre", 0),
                            tempo_servico=item.get("tempo_servico", 0),
                            pimprod_refeicao=item.get("pimprod_Refeicao_2", 0),
                            tempo_minatend=item.get("tempo_minatend"),
                            tempo_medatend=item.get("tempo_medatend"),
                            tempo_maxatend=item.get("tempo_maxatend"),
                        )
                        total += 1
                except Exception:
                    logger.exception("[vyrtos] Erro em %s item=%s", op.nome, item.get("data"))

            if len(dados) < 1000:
                break
            offset += 1000

    logger.info("[vyrtos] %d registros inseridos.", total)
    return total


def importar_eventos_atendentes():
    hoje = datetime.now().date()
    operadores = Operador.objects.filter(ativo=True, fila=1)
    total_novos = 0
    total_atualizados = 0

    for op in operadores:
        offset = 0
        while True:
            params = {
                "initial_date": hoje.strftime("%d/%m/%Y"),
                "final_date": hoje.strftime("%d/%m/%Y"),
                "initial_hour": "00:00:00",
                "final_hour": "23:59:59",
                "fixed": 0,
                "week": [],
                "agents": [op.operador_id],
                "queues": [1],
                "options": {"sort": {"data": 1}, "offset": offset, "count": 1000},
                "conf": {},
            }

            response = delgrande_client.get_attendants_events(params)
            if not response:
                break
            dados = response.get("result", {}).get("data", [])
            if not dados:
                break

            for item in dados:
                try:
                    data_inicio = _parse_datetime(item.get("dataInicio"))
                    data_fim = _parse_datetime(item.get("dataFim"))

                    if not item.get("evento") and not data_inicio:
                        continue

                    duracao = (data_fim - data_inicio) if data_inicio and data_fim else _parse_timedelta(item.get("duracao"))

                    defaults = {
                        "data": _parse_date(item.get("data")) or (data_inicio.date() if data_inicio else hoje),
                        "nome_atendente": op.nome,
                        "evento": item.get("evento") or "-",
                        "parametro": item.get("parametro") or None,
                        "nome_pausa": item.get("nomePausa") or None,
                        "data_fim": data_fim,
                        "sinaliza_duracao": str(item.get("sinalizaDuracao", "")).strip() in ("1", "True", "true"),
                        "duracao": duracao,
                        "complemento": item.get("complemento") or None,
                    }

                    obj, created = EventosAtendentes.objects.update_or_create(
                        atendente=op.operador_id,
                        data_inicio=data_inicio,
                        defaults=defaults,
                    )
                    if created:
                        total_novos += 1
                    else:
                        total_atualizados += 1

                except Exception:
                    logger.exception("[eventos] Erro em %s", op.nome)

            offset += 1000

    logger.info("[eventos] novos=%d atualizados=%d", total_novos, total_atualizados)
    return total_novos, total_atualizados


def importar_registro_chamadas():
    hoje = datetime.now().date()
    total = 0
    offset = 0

    while True:
        params = {
            "initial_date": hoje.strftime("%d/%m/%Y"),
            "final_date": hoje.strftime("%d/%m/%Y"),
            "initial_hour": "00:00:00",
            "final_hour": "23:59:59",
            "options": json.dumps({"sort": {"data": -1}, "offset": offset, "count": 100}),
        }

        response = delgrande_client.get_call_detailing_outgoing(params)
        dados = response.get("result", {}).get("data", [])

        if not dados:
            break

        for item in dados:
            try:
                unique_id = item.get("uniqueID")
                if not unique_id:
                    continue
                if RegistroChamadas.objects.filter(unique_id=unique_id).exists():
                    continue

                RegistroChamadas.objects.create(
                    data_hora=datetime.strptime(item["dataHora"], "%Y-%m-%d %H:%M:%S"),
                    unique_id=unique_id,
                    status=item.get("status"),
                    numero=item.get("numero"),
                    tempo_espera=item.get("tempoEspera"),
                    tempo_atendimento=item.get("tempoAtendimento"),
                    nome_atendente=item.get("nomeAtendente"),
                    motivo=item.get("motivo"),
                    sub_motivo=item.get("subMotivo"),
                    desconexao_local=item.get("desconexaoLocal"),
                )
                total += 1
            except Exception:
                logger.exception("[registro_chamadas] Erro no item %s", item.get("uniqueID"))

        if len(dados) < 100:
            break
        offset += 100

    logger.info("[registro_chamadas] %d inseridos.", total)
    return total

def _parse_time(valor: str):
    if not valor or str(valor).strip() in ["-", ""]:
        return None
    return valor

def _parse_bool_field(valor) -> bool | None:
    if valor is None:
        return None
    return str(valor).strip() in ("1", "True", "true", "S", "s")


def importar_detalhes_chamadas():
    hoje = datetime.now().date()
    operadores_ids = list(
        Operador.objects.filter(ativo=True, fila=1).values_list("operador_id", flat=True)
    )
    total_inseridos = 0
    total_atualizados = 0
    offset = 0

    while True:
        params = {
            "initial_date": hoje.strftime("%d/%m/%Y"),
            "final_date": hoje.strftime("%d/%m/%Y"),
            "initial_hour": "00:00:00",
            "final_hour": "23:59:59",
            "fixed": 1,
            "week": "1,2,3,4,5",
            "agents": operadores_ids,
            "queues": [1],
            "transfer_display": 1,
            "conf": json.dumps({"call_answered": 1, "call_abandoned": 0}),
            "options": json.dumps({"sort": {"data": -1}, "offset": offset, "count": 100}),
        }

        response = delgrande_client.get_call_detailing(params)
        if not response or "result" not in response:
            break

        dados = response["result"].get("data", [])
        if not dados:
            break

        for item in dados:
            uid = item.get("uniqueID")
            if not uid:
                continue

            fields = {
                "id_fila": item.get("idFila"),
                "nome_fila": item.get("nomeFila"),
                "data": _parse_date(item.get("data")),
                "tipo": item.get("tipo"),
                "numero": item.get("numero"),
                "origem": item.get("origem"),
                "tipo_origem": item.get("tipoOrigem"),
                "fila_origem": item.get("filaOrigem"),
                "hora_entrada_pos": _parse_time(item.get("horaEntradaPos")),
                "hora_atendimento": _parse_time(item.get("horaAtendimento")),
                "hora_termino_pos": _parse_time(item.get("horaTerminoPos")),
                "tempo_espera": _parse_timedelta(item.get("tempoEspera")),
                "tempo_atendimento": _parse_timedelta(item.get("tempoAtendimento")),
                "numero_atendente": item.get("numeroAtendente"),
                "nome_atendente": item.get("nomeAtendente"),
                "desconexao_local": _parse_bool_field(item.get("desconexaoLocal")),
                "transferencia": item.get("transferencia"),
                "motivo": item.get("motivo"),
                "rotulo_sub_motivo": item.get("rotuloSubMotivo"),
                "sub_motivo": item.get("subMotivo"),
                "is_atendida": _parse_bool_field(item.get("isAtendida")),
                "is_abandonada": _parse_bool_field(item.get("isAbandonada")),
                "is_transbordo_por_tempo": _parse_bool_field(item.get("isTransbordoPorTempo")),
                "is_transbordo_por_tecla": _parse_bool_field(item.get("isTransbordoPorTecla")),
                "is_incompleta": _parse_bool_field(item.get("isIncompleta")),
                "numero_sem_formato": item.get("numeroSemFormato"),
                "tipo_abandonada": item.get("tipoAbandonada"),
                "nome": item.get("Nome"),
                "protocolo": item.get("protocolo"),
                "retentativa_sucesso": _parse_bool_field(item.get("retentativaSucesso")),
            }

            obj, created = ChamadasDetalhes.objects.update_or_create(unique_id=uid, defaults=fields)
            if created:
                total_inseridos += 1
            else:
                total_atualizados += 1

        if len(dados) < 100:
            break
        offset += 100

    logger.info("[detalhes_chamadas] inseridos=%d atualizados=%d", total_inseridos, total_atualizados)
    return total_inseridos, total_atualizados