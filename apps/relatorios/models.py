from django.db import models

class RelatorioColaboradores(models.Model):
    chave = models.CharField(max_length=20, null=True)
    operador = models.CharField(max_length=20, null=True)
    grupo = models.CharField(max_length=20, null=True)
    nome_status = models.CharField(max_length=50, null=True)
    reaberto = models.CharField(max_length=50, null=True)
    first_call = models.CharField(max_length=1, null=True)
    tempo_sem_interacao = models.CharField(max_length=50, null=True)
    sla1_expirado = models.CharField(max_length=20, null=True)
    nome_sla1_status = models.CharField(max_length=50, null=True)
    sla2_expirado = models.CharField(max_length=20, null=True)
    nome_sla2_status = models.CharField(max_length=50, null=True)
    pesquisa_satisfacao_respondido = models.CharField(max_length=1, null=True)
    nome_solicitacao = models.CharField(max_length=100, null=True)
    fantasia = models.CharField(max_length=100, null=True)
    nome_completo_solicitante = models.CharField(max_length=100, null=True)
    cod_chamado = models.CharField(max_length=20, null=True)
    data_criacao = models.DateField(null=True)
    data_finalizacao = models.DateField(null=True)
    possui_ps = models.CharField(max_length=1, null=True)
    ps_expirou = models.CharField(max_length=1, null=True)

    class Meta:
        db_table = 'relatorio_colaboradores'