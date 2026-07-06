from django.shortcuts import render, redirect
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt


def get_nav_items(user):
    items = []
    if user.is_portal_admin:
        items += [
            {"type": "section", "label": "Análise"},
            {"type": "link", "label": "Insights", "icon": "layout-dashboard", "url": "/insights/", "url_name": "insights"},
            {"type": "link", "label": "Operações", "icon": "briefcase", "url": "/operacoes/", "url_name": "operacoes"},
            {"type": "link", "label": "OKRs", "icon": "target", "url": "/okrs/", "url_name": "okrs"},
            {"type": "link", "label": "Monitor", "icon": "tv", "url": "/monitor/", "url_name": "monitor"},
            {"type": "section", "label": "Sistema"},
            {"type": "link", "label": "Gerenciamento", "icon": "settings", "url": "/admin/", "url_name": "admin"},
        ]
    else:
        items += [
            {"type": "section", "label": "Meu Painel"},
            {"type": "link", "label": "Desempenho", "icon": "user", "url": "/painel/", "url_name": "agente_painel"},
        ]
    return items


class BasePageView(View):
    template_name = None

    def get_context(self, request, **kwargs):
        return {
            "nav_items": get_nav_items(request.user),
        }

    def get(self, request, *args, **kwargs):
        context = self.get_context(request)
        return render(request, self.template_name, context)


class InsightsView(BasePageView):
    template_name = "pages/insights.html"

    def get_context(self, request, **kwargs):
        ctx = super().get_context(request)
        ctx['kpi_chamados'] = [
            {'label': 'Criados', 'value': '--', 'data_kpi': 'cham-criados'},
            {'label': 'Resolvidos', 'value': '--', 'data_kpi': 'cham-resolvidos'},
            {'label': 'Abertos', 'value': '--', 'data_kpi': 'cham-abertos'},
            {'label': 'Reabertos', 'value': '--', 'data_kpi': 'cham-reabertos'},
            {'label': 'FCR', 'value': '--', 'data_kpi': 'cham-fcr'},
        ]
        ctx['kpi_ligacoes'] = [
            {'label': 'Atendidas', 'value': '--', 'data_kpi': 'lig-atendidas'},
            {'label': 'Efetuadas', 'value': '--', 'data_kpi': 'lig-efetuadas'},
            {'label': 'Perdidas', 'value': '--', 'data_kpi': 'lig-perdidas'},
            {'label': 'Transferidas', 'value': '--', 'data_kpi': 'lig-transferidas'},
        ]
        ctx['kpi_tempo'] = [
            {'label': 'TMA', 'value': '--', 'data_kpi': 'tma'},
            {'label': 'TMS', 'value': '--', 'data_kpi': 'tms'},
            {'label': 'TMIN', 'value': '--', 'data_kpi': 'tmin'},
            {'label': 'TMAX', 'value': '--', 'data_kpi': 'tmax'},
        ]
        ctx['kpi_sla'] = [
            {'label': 'Atend. Expirado', 'value': '--', 'data_kpi': 'sla-atend-exp', 'style': 'danger'},
            {'label': 'Atend. Compliance', 'value': '--', 'data_kpi': 'sla-atend-comp', 'style': 'success'},
            {'label': 'Resol. Expirado', 'value': '--', 'data_kpi': 'sla-resol-exp', 'style': 'danger'},
            {'label': 'Resol. Compliance', 'value': '--', 'data_kpi': 'sla-resol-comp', 'style': 'success'},
        ]
        ctx['kpi_satisfacao'] = [
            {'label': 'CSAT', 'value': '--', 'data_kpi': 'csat-pct', 'style': 'success'},
            {'label': 'Avaliados', 'value': '--', 'data_kpi': 'csat-total'},
            {'label': 'NPS', 'value': '--', 'data_kpi': 'nps'},
            {'label': 'CES', 'value': '--', 'data_kpi': 'ces'},
        ]
        return ctx


class OperacoesView(BasePageView):
    template_name = "pages/operacoes.html"


class AgentePainelView(BasePageView):
    template_name = "pages/agente/painel.html"

    def get_context(self, request, **kwargs):
        ctx = super().get_context(request)
        ctx["agent"] = request.user
        return ctx


class MonitorView(View):
    def get(self, request):
        return render(request, "pages/monitor.html", {})
    

class OkrsView(BasePageView):
    template_name = "pages/okrs.html"

    def get_context(self, request, **kwargs):
        ctx = super().get_context(request)
        ctx['kpi_reabertos'] = [
            {'label': 'Total Reabertos', 'value': '--', 'data_kpi': 'reab-total'},
            {'label': 'Total Chamados',  'value': '--', 'data_kpi': 'reab-chamados'},
            {'label': '% Reabertura',    'value': '--', 'data_kpi': 'reab-pct'},
        ]
        ctx['kpi_fcr'] = [
            {'label': 'FCR Resolvidos', 'value': '--', 'data_kpi': 'fcr-total'},
            {'label': 'Total Chamados', 'value': '--', 'data_kpi': 'fcr-chamados'},
            {'label': '% FCR',          'value': '--', 'data_kpi': 'fcr-pct'},
        ]
        ctx['kpi_tempo'] = [
            {'label': 'TMA',      'value': '--', 'data_kpi': 'tma'},
            {'label': 'TMS',      'value': '--', 'data_kpi': 'tms'},
            {'label': 'Chamados', 'value': '--', 'data_kpi': 'tma-chamados'},
        ]
        ctx['kpi_sla'] = [
            {'label': 'SLA Atend. OK', 'value': '--', 'data_kpi': 'sla-atend-ok'},
            {'label': 'SLA Resol. OK', 'value': '--', 'data_kpi': 'sla-resol-ok'},
            {'label': 'Total',         'value': '--', 'data_kpi': 'sla-total'},
        ]
        ctx['kpi_csat'] = [
            {'label': 'CSAT',          'value': '--', 'data_kpi': 'csat-pct'},
            {'label': 'Satisfatórias', 'value': '--', 'data_kpi': 'csat-sat'},
            {'label': 'Respostas',     'value': '--', 'data_kpi': 'csat-total'},
        ]
        ctx['metas_fields'] = [
            ('reabertos',             '% Reabertura Meta',   'ex: 5.0'),
            ('fcr',                   '% FCR Meta',          'ex: 80.0'),
            ('tma',                   'TMA Meta (min)',       'ex: 15'),
            ('tms',                   'TMS Meta (min)',       'ex: 30'),
            ('tmin',                  'T. Mínimo (min)',      'ex: 2'),
            ('tmax',                  'T. Máximo (min)',      'ex: 60'),
            ('sla_atendimento_prazo', 'SLA Atendimento (%)', 'ex: 95.0'),
            ('sla_resolucao_prazo',   'SLA Resolução (%)',   'ex: 90.0'),
            ('csat',                  'CSAT Meta (%)',        'ex: 85.0'),
        ]
        ctx['chart_tabs'] = [
            ('tab-sla',  'SLA'),
            ('tab-fcr',  'FCR'),
            ('tab-tma',  'TMA / TMS'),
            ('tab-csat', 'CSAT'),
            ('tab-reab', 'Reabertura'),
        ]
        return ctx