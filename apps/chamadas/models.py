from django.db import models


class ChamadasDetalhes(models.Model):
    id_fila = models.CharField(max_length=50, null=True)
    nome_fila = models.CharField(max_length=50, null=True)
    unique_id = models.CharField(max_length=50, unique=True, null=True)
    data = models.DateField(null=True)
    tipo = models.CharField(max_length=20, null=True)
    numero = models.CharField(max_length=15, null=True)
    origem = models.CharField(max_length=15, null=True)
    tipo_origem = models.CharField(max_length=20, null=True)
    fila_origem = models.CharField(max_length=30, null=True)
    hora_entrada_pos = models.TimeField(null=True)
    hora_atendimento = models.TimeField(null=True)
    hora_termino_pos = models.TimeField(null=True)
    tempo_espera = models.DurationField(null=True)
    tempo_atendimento = models.DurationField(null=True)
    numero_atendente = models.CharField(max_length=20, null=True)
    nome_atendente = models.CharField(max_length=30, null=True)
    desconexao_local = models.BooleanField(null=True)
    transferencia = models.CharField(max_length=50, null=True)
    motivo = models.CharField(max_length=20, null=True)
    rotulo_sub_motivo = models.CharField(max_length=20, null=True)
    sub_motivo = models.CharField(max_length=20, null=True)
    is_atendida = models.BooleanField(null=True)
    is_abandonada = models.BooleanField(null=True)
    is_transbordo_por_tempo = models.BooleanField(null=True)
    is_transbordo_por_tecla = models.BooleanField(null=True)
    is_incompleta = models.BooleanField(null=True)
    numero_sem_formato = models.CharField(max_length=50, null=True)
    tipo_abandonada = models.CharField(max_length=50, null=True)
    nome = models.CharField(max_length=30, null=True)
    protocolo = models.CharField(max_length=50, null=True)
    retentativa_sucesso = models.BooleanField(null=True)
    data_importacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'detalhes_chamadas'


class RegistroChamadas(models.Model):
    data_hora = models.DateTimeField(null=True)
    unique_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, null=True)
    numero = models.CharField(max_length=20, null=True)
    tempo_espera = models.CharField(max_length=20, null=True)
    tempo_atendimento = models.CharField(max_length=20, null=True)
    nome_atendente = models.CharField(max_length=50, null=True)
    motivo = models.CharField(max_length=20, null=True)
    sub_motivo = models.CharField(max_length=20, null=True)
    desconexao_local = models.CharField(max_length=20, null=True)
    data_importacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'registro_chamadas_saida'