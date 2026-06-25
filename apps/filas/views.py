from django.http import JsonResponse
from django.views import View
from apps.filas.services import fila_suporte, fila_vyrtos, agentes_online


class FilaSuporteView(View):
    def get(self, request):
        return JsonResponse({'status': 'success', **fila_suporte()})


class FilaVyrtosView(View):
    def get(self, request):
        return JsonResponse({'status': 'success', **fila_vyrtos()})


class AgentesOnlineView(View):
    def get(self, request):
        return JsonResponse({'status': 'success', 'members': agentes_online()})