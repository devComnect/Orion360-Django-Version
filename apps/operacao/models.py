from django.db import models


class TipoOcorrencia(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nome = models.CharField(max_length=100)

    class Meta:
        db_table = 'operacao_tipo_ocorrencia'
        verbose_name = 'Tipo de Ocorrência'
        verbose_name_plural = 'Tipos de Ocorrência'
        ordering = ['nome']

    def __str__(self):
        return f'{self.codigo} - {self.nome}'