import logging
from datetime import datetime
from django.utils import timezone
from apps.deskmanager.client import deskmanager_client
from apps.deskmanager.models import Chamado, Categoria, PesquisaSatisfacao, Grupos
from apps.relatorios.models import RelatorioColaboradores

logger = logging.getLogger(__name__)

COLUNAS_CHAMADOS = {
    "Chave": "on", "CodChamado": "on", "NomePrioridade": "on",
    "DataCriacao": "on", "HoraCriacao": "on", "DataFinalizacao": "on",
    "HoraFinalizacao": "on", "NomeStatus": "on", "Assunto": "on",
    "Descricao": "on", "SolicitanteEmail": "on", "NomeOperador": "on",
    "TotalAcoes": "on", "TotalAnexos": "on", "Sla": "on",
    "CodGrupo": "on", "NomeGrupo": "on", "CodSolicitacao": "on",
    "CodSubCategoria": "on", "CodTipoOcorrencia": "on", "CodCategoriaTipo": "on",
    "CodPrioridadeAtual": "on", "CodStatusAtual": "on",
    "Sla1Expirado": "on", "Sla2Expirado": "on",
    "TempoRestantePrimeiroAtendimento": "on", "TempoRestanteSegundoAtendimento": "on",
    "NomeSla1Status": "on", "NomeSla2Status": "on",
}


def _parse_datetime(data_str: str, hora_str: str | None) -> datetime | None:
    if not data_str or data_str.strip() in ("", "0000-00-00"):
        return None
    try:
        if hora_str:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
                try:
                    naive = datetime.strptime(f"{data_str} {hora_str}", fmt)
                    return timezone.make_aware(naive)
                except ValueError:
                    continue
        naive = datetime.strptime(data_str, "%Y-%m-%d")
        return timezone.make_aware(naive)
    except Exception:
        return None


def _parse_date(data_str: str):
    if not data_str:
        return None
    for fmt in ("%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(data_str, fmt).date()
        except ValueError:
            continue
    return None


def importar_chamados():
    payload = {
        "Pesquisa": "", "Tatual": "", "Ativo": "Todos", "StatusSLA": "N",
        "Colunas": COLUNAS_CHAMADOS,
        "Ordem": [{"Coluna": "Chave", "Direcao": "false"}],
    }
    data = deskmanager_client.lista_chamados(payload)
    chamados_api = data.get("root", [])
    inseridos = atualizados = 0

    for chamado in chamados_api:
        try:
            data_criacao = _parse_datetime(chamado.get("DataCriacao"), chamado.get("HoraCriacao"))
            if not data_criacao:
                continue

            data_finalizacao = _parse_datetime(chamado.get("DataFinalizacao"), chamado.get("HoraFinalizacao"))
            chave = chamado.get("Chave")
            if not chave:
                continue

            mes_referencia = f"{data_criacao.year}-{data_criacao.month:02d}"

            fields = {
                "cod_chamado": chamado.get("CodChamado"),
                "data_criacao": data_criacao,
                "data_finalizacao": data_finalizacao,
                "nome_status": chamado.get("NomeStatus"),
                "nome_grupo": chamado.get("NomeGrupo"),
                "cod_solicitacao": chamado.get("CodSolicitacao"),
                "operador": chamado.get("NomeOperador"),
                "sla_atendimento": chamado.get("Sla1Expirado"),
                "sla_resolucao": chamado.get("Sla2Expirado"),
                "cod_categoria_tipo": chamado.get("CodCategoriaTipo"),
                "cod_sub_categoria": chamado.get("CodSubCategoria"),
                "cod_tipo_ocorrencia": chamado.get("CodTipoOcorrencia"),
                "solicitante_email": chamado.get("SolicitanteEmail"),
                "nome_prioridade": chamado.get("NomePrioridade"),
                "status_sla_atendimento": chamado.get("NomeSla1Status"),
                "status_sla_resolucao": chamado.get("NomeSla2Status"),
                "restante_p_atendimento": chamado.get("TempoRestantePrimeiroAtendimento"),
                "restante_s_atendimento": chamado.get("TempoRestanteSegundoAtendimento"),
                "mes_referencia": mes_referencia,
            }

            _, created = Chamado.objects.update_or_create(
                chave=chave, mes_referencia=mes_referencia, defaults=fields
            )
            if created:
                inseridos += 1
            else:
                atualizados += 1

        except Exception:
            logger.exception("[chamados] Erro no chamado %s", chamado.get("CodChamado"))

    logger.info("[chamados] inseridos=%d atualizados=%d", inseridos, atualizados)
    return inseridos, atualizados


def importar_categorias():
    payload = {
        "Pesquisa": "", "Ativo": "S",
        "Ordem": [{"Coluna": "SubCategoria", "Direcao": "true"}],
    }
    data = deskmanager_client.lista_subcategorias(payload)
    categorias = data.get("root", [])
    total = 0

    for cat in categorias:
        chave = cat.get("Chave")
        if not chave:
            continue
        Categoria.objects.update_or_create(
            chave=chave,
            defaults={
                "sequencia": cat.get("Sequencia"),
                "sub_categoria": cat.get("SubCategoria"),
                "categoria": cat.get("Categoria"),
                "data_importacao": datetime.now(),
            },
        )
        total += 1

    logger.info("[categorias] %d processadas.", total)
    return total


def importar_grupos():
    payload = {
        "Pesquisa": "", "Ativo": "1",
        "Ordem": [{"Coluna": "Nome", "Direcao": "true"}],
    }
    data = deskmanager_client.lista_grupos(payload)
    grupos = data.get("root", [])
    total = 0

    for grupo in grupos:
        chave = grupo.get("Chave")
        if not chave:
            continue
        Grupos.objects.update_or_create(
            chave=chave,
            defaults={
                "nome": grupo.get("Nome", ""),
                "email": grupo.get("Email", ""),
                "opcoes": grupo.get("Opcoes"),
                "bloqueado": grupo.get("Bloqueado"),
                "qtd_operadores": grupo.get("QtdOperadores", 0),
                "smtp_ativo": grupo.get("SmtpAtivo"),
            },
        )
        total += 1

    logger.info("[grupos] %d processados.", total)
    return total


def importar_pesquisa_satisfacao():
    payload = {
        "Pesquisa": "", "Respondidas": "", "ModoExibicao": "Alternativa",
        "Colunas": {
            "ReferenciaChamado": "on", "AssuntoChamado": "on",
            "DataRespostaChamado": "on", "DataFinalizacaoChamado": "on",
            "Empresa": "on", "Solicitante": "on", "Operador": "on",
            "Grupo": "on", "Questionarios": "on", "Questoes": "on",
            "Alternativas": "on", "RespDissertativa": "on",
        },
        "Filtro": {
            "CodPS": [""], "CodQuestao": [""], "DataPersonalizada": [""],
            "PesquisaSatisfacaoData": [""], "DataPersonalizada2": [""],
            "ExpiraPesquisaSatisfacao": [""],
        },
    }
    data = deskmanager_client.pesquisa_satisfacao(payload)
    registros = data.get("root", [])

    existentes = set(
        PesquisaSatisfacao.objects.values_list("referencia_chamado", flat=True)
    )
    novos = []

    for item in registros:
        ref = item.get("ReferenciaChamado")
        if not ref or ref in existentes:
            continue
        novos.append(PesquisaSatisfacao(
            referencia_chamado=ref,
            assunto=item.get("AssuntoChamado"),
            data_resposta=_parse_date(item.get("DataRespostaChamado")),
            data_finalizacao=_parse_date(item.get("DataFinalizacaoChamado")),
            empresa=item.get("Empresa"),
            solicitante=item.get("Solicitante"),
            operador=item.get("Operador"),
            grupo=item.get("Grupo"),
            questionario=item.get("Questionarios"),
            questao=item.get("Questoes"),
            alternativa=item.get("Alternativas"),
            resposta_dissertativa=item.get("RespDissertativa"),
        ))

    if novos:
        PesquisaSatisfacao.objects.bulk_create(novos, ignore_conflicts=True)

    logger.info("[pesquisa_satisfacao] %d inseridos.", len(novos))
    return len(novos)


COD_COLABORADORES = {
    "Gustavo": "90", "Danilo": "91", "Henrique": "89", "Lucas": "88",
    "Matheus": "87", "Rafael": "86", "Raysa": "85", "Renato": "84",
    "Fernando": "94", "Luciano": "95", "Eduardo": "93", "Chrysthyanne": "92",
}


def importar_relatorio_colaboradores():
    total_inseridos = total_atualizados = 0

    for nome, codigo in COD_COLABORADORES.items():
        payload = {"Chave": codigo, "APartirDe": "0", "Total": "50000"}
        data = deskmanager_client.relatorio_colaboradores(payload)
        chamados = data.get("root", [])

        if not isinstance(chamados, list):
            logger.warning("[relatorio] Resposta inesperada para %s", nome)
            continue

        for item in chamados:
            cod_chamado = item.get("CodChamado")
            if not cod_chamado:
                continue

            fields = {
                "chave": codigo,
                "operador": nome,
                "grupo": item.get("NomeGrupo"),
                "nome_status": item.get("NomeStatus"),
                "reaberto": item.get("Reaberto"),
                "first_call": item.get("FirstCall"),
                "tempo_sem_interacao": item.get("TempoSemInteracao"),
                "sla1_expirado": item.get("Sla1Expirado"),
                "nome_sla1_status": item.get("NomeSla1Status"),
                "sla2_expirado": item.get("Sla2Expirado"),
                "nome_sla2_status": item.get("NomeSla2Status"),
                "pesquisa_satisfacao_respondido": item.get("PesquisaSatisfacaoRespondido"),
                "nome_solicitacao": item.get("NomeSolicitacao"),
                "fantasia": item.get("Fantasia"),
                "nome_completo_solicitante": item.get("NomeCompletoSolicitante"),
                "data_criacao": _parse_date(item.get("DataCriacao")),
                "data_finalizacao": _parse_date(item.get("DataFinalizacao")),
                "possui_ps": item.get("PossuiPS"),
                "ps_expirou": item.get("PSExpirou"),
            }

            _, created = RelatorioColaboradores.objects.update_or_create(
                cod_chamado=cod_chamado, defaults=fields
            )
            if created:
                total_inseridos += 1
            else:
                total_atualizados += 1

    logger.info("[relatorio_colaboradores] inseridos=%d atualizados=%d", total_inseridos, total_atualizados)
    return total_inseridos, total_atualizados