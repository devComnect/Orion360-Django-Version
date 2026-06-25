from django.db import models

class Metas(models.Model):
    reabertos = models.FloatField(null=True)
    fcr = models.FloatField(null=True)
    tma = models.FloatField(null=True)
    tms = models.FloatField(null=True)
    tmin = models.FloatField(null=True)
    tmax = models.FloatField(null=True)
    sla_atendimento_prazo = models.FloatField(null=True)
    sla_resolucao_prazo = models.FloatField(null=True)
    csat = models.FloatField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'metas'

    def __str__(self):
        return f'Metas #{self.pk}'