from django.db import models

class PerformanceColaboradores(models.Model):
    name = models.CharField(max_length=20)
    operador_id = models.IntegerField(db_index=True)
    data = models.DateField(db_index=True)
    ch_atendidas = models.IntegerField(default=0)
    ch_naoatendidas = models.IntegerField(default=0)
    tempo_online = models.IntegerField(default=0)
    tempo_livre = models.IntegerField(default=0)
    tempo_servico = models.IntegerField(default=0)
    pimprod_refeicao = models.IntegerField(default=0)
    pimprod_toalete = models.IntegerField(default=0)
    pimprod_lanche = models.IntegerField(default=0)
    pimprod_pessoal = models.IntegerField(default=0)
    tempo_minatend = models.IntegerField(null=True, blank=True)
    tempo_medatend = models.FloatField(null=True, blank=True)
    tempo_maxatend = models.IntegerField(null=True, blank=True)
    data_importacao = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('operador_id', 'data')]
        db_table = 'performance_colaboradores'

    def __str__(self):
        return f'{self.name} - {self.data}'


class DesempenhoAtendenteVyrtos(models.Model):
    name = models.CharField(max_length=20)
    operador_id = models.IntegerField(db_index=True)
    data = models.DateField(db_index=True)
    ch_atendidas = models.IntegerField(default=0)
    ch_naoatendidas = models.IntegerField(default=0)
    tempo_online = models.IntegerField(default=0)
    tempo_livre = models.IntegerField(default=0)
    tempo_servico = models.IntegerField(default=0)
    pimprod_refeicao = models.IntegerField(default=0)
    tempo_minatend = models.IntegerField(null=True, blank=True)
    tempo_medatend = models.FloatField(null=True, blank=True)
    tempo_maxatend = models.IntegerField(null=True, blank=True)
    data_importacao = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'desempenho_atendente_vyrtos'

    def __str__(self):
        return f'{self.name} - {self.data}'
    

class Operador(models.Model):
    operador_id = models.IntegerField(unique=True)
    nome = models.CharField(max_length=50)
    fila = models.IntegerField(help_text='1=Suporte, 10=Vyrtos')
    ativo = models.BooleanField(default=True)

    class Meta:
        db_table = 'operadores'

    def __str__(self):
        return f'{self.nome} ({self.operador_id})'