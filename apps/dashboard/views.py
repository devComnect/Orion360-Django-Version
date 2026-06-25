from django.http import JsonResponse
from django.views import View
from apps.dashboard.services import (
    sla_andamento_suporte, sla_andamento_grupos,
    chamados_por_grupo_mes_atual, abertos_vs_resolvidos_hoje,
    desempenho_atendentes_hoje, desempenho_vyrtos_hoje,
)
from apps.deskmanager.client import deskmanager_client


class SlaAndamentoSuporteView(View):
    def get(self, request):
        return JsonResponse(sla_andamento_suporte())


class SlaAndamentoGruposView(View):
    def get(self, request):
        return JsonResponse(sla_andamento_grupos())


class ChamadosPorGrupoMesView(View):
    def get(self, request):
        return JsonResponse(chamados_por_grupo_mes_atual())


class AbertosVsResolvidosHojeView(View):
    def get(self, request):
        return JsonResponse(abertos_vs_resolvidos_hoje())


class DesempenhoAtendentesHojeView(View):
    def get(self, request):
        data = desempenho_atendentes_hoje()
        return JsonResponse({'status': 'success', 'data': data})


class DesempenhoVyrtosHojeView(View):
    def get(self, request):
        data = desempenho_vyrtos_hoje()
        return JsonResponse({'status': 'success', 'data': data})


class TotalChamadosFilaView(View):
    def get(self, request):
        payload = {
            "Pesquisa": "", "Tatual": "", "Ativo": "Todos", "StatusSLA": "N",
            "Colunas": {"Chave": "on"},
            "Ordem": [{"Coluna": "Chave", "Direcao": "false"}],
        }
        data = deskmanager_client.lista_chamados(payload)
        return JsonResponse({'status': 'success', 'total_chamados': data.get('total', 0)})