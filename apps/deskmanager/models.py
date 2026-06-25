from django.db import models

class Chamado(models.Model):
    chave = models.IntegerField()
    cod_chamado = models.CharField(max_length=20)
    nome_prioridade = models.CharField(max_length=20, null=True)
    data_criacao = models.DateTimeField()
    data_finalizacao = models.DateTimeField(null=True)
    nome_status = models.CharField(max_length=50, null=True)
    assunto = models.TextField(null=True)
    descricao = models.TextField(null=True)
    solicitante_email = models.CharField(max_length=50, null=True)
    operador = models.CharField(max_length=50, null=True)
    total_acoes = models.IntegerField(null=True)
    total_anexos = models.IntegerField(null=True)
    sla_atendimento = models.CharField(max_length=20, null=True)
    sla_resolucao = models.CharField(max_length=20, null=True)
    nome_grupo = models.CharField(max_length=50, null=True)
    cod_solicitacao = models.CharField(max_length=10, null=True)
    cod_tipo_ocorrencia = models.CharField(max_length=10, null=True)
    cod_categoria_tipo = models.CharField(max_length=10, null=True)
    status_sla_atendimento = models.CharField(max_length=100, null=True)
    status_sla_resolucao = models.CharField(max_length=100, null=True)
    restante_p_atendimento = models.CharField(max_length=50, null=True)
    restante_s_atendimento = models.CharField(max_length=50, null=True)
    tipo_vinculo = models.CharField(max_length=10, null=True)
    mes_referencia = models.CharField(max_length=7)
    data_importacao = models.DateTimeField(auto_now=True)
    cod_sub_categoria = models.CharField(max_length=20, null=True, blank=True)


    class Meta:
        unique_together = [('chave', 'mes_referencia')]
        db_table = 'chamados'

    def __str__(self):
        return self.cod_chamado


class Categoria(models.Model):
    chave = models.IntegerField(primary_key=True)
    sequencia = models.CharField(max_length=20, null=True)
    sub_categoria = models.CharField(max_length=100, null=True)
    categoria = models.CharField(max_length=100, null=True)
    data_importacao = models.DateTimeField(null=True)

    class Meta:
        db_table = 'categoria'


class PesquisaSatisfacao(models.Model):
    referencia_chamado = models.CharField(max_length=50, unique=True)
    assunto = models.CharField(max_length=255, null=True)
    data_resposta = models.DateField(null=True)
    data_finalizacao = models.DateField(null=True)
    empresa = models.CharField(max_length=100, null=True)
    solicitante = models.CharField(max_length=100, null=True)
    operador = models.CharField(max_length=50, null=True)
    grupo = models.CharField(max_length=100, null=True)
    questionario = models.CharField(max_length=255, null=True)
    questao = models.TextField(null=True)
    alternativa = models.CharField(max_length=100, null=True)
    resposta_dissertativa = models.TextField(null=True)

    class Meta:
        db_table = 'pesquisa_satisfacao'


class Grupos(models.Model):
    chave = models.CharField(max_length=10, unique=True)
    nome = models.CharField(max_length=50)
    email = models.CharField(max_length=100)
    opcoes = models.TextField(null=True)
    bloqueado = models.CharField(max_length=20, null=True)
    qtd_operadores = models.IntegerField(default=0)
    smtp_ativo = models.CharField(max_length=10, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'grupos'