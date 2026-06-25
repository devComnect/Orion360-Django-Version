from django.db import models

class EventosAtendentes(models.Model):
    data = models.DateField(db_index=True)
    atendente = models.IntegerField(null=True, db_index=True)
    nome_atendente = models.CharField(max_length=50, null=True)
    evento = models.CharField(max_length=50, null=True)
    parametro = models.CharField(max_length=10, null=True)
    nome_pausa = models.CharField(max_length=50, null=True)
    data_inicio = models.DateTimeField(null=True)
    data_fim = models.DateTimeField(null=True)
    sinaliza_duracao = models.BooleanField(default=False)
    duracao = models.DurationField(null=True)
    complemento = models.CharField(max_length=50, null=True)
    data_importacao = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eventos_atendente'

    def __str__(self):
        return f'{self.evento} - {self.nome_atendente} ({self.data})'