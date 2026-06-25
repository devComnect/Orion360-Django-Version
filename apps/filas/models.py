from django.db import models

class FilaSuporte(models.Model):
    numero = models.IntegerField(null=True)
    nome = models.CharField(max_length=50, null=True)
    tipo = models.CharField(max_length=10, null=True)
    chamadas_completadas = models.IntegerField(null=True)
    chamadas_abandonadas = models.IntegerField(null=True)
    transbordo = models.IntegerField(null=True)
    chamadas_recebidas = models.IntegerField(null=True)
    tempo_espera = models.IntegerField(null=True)
    tempo_fala = models.IntegerField(null=True)
    nivel_servico = models.FloatField(null=True)
    data = models.DateTimeField(null=True)

    class Meta:
        db_table = 'fila_suporte'


class FilaVyrtos(models.Model):
    numero = models.IntegerField(null=True)
    nome = models.CharField(max_length=50, null=True)
    tipo = models.CharField(max_length=10, null=True)
    chamadas_completadas = models.IntegerField(null=True)
    chamadas_abandonadas = models.IntegerField(null=True)
    transbordo = models.IntegerField(null=True)
    chamadas_recebidas = models.IntegerField(null=True)
    tempo_espera = models.IntegerField(null=True)
    tempo_fala = models.IntegerField(null=True)
    nivel_servico = models.FloatField(null=True)
    data = models.DateTimeField(null=True)

    class Meta:
        db_table = 'fila_vyrtus'