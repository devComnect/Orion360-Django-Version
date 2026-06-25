from django.db import models

class Turnos(models.Model):
    matutino_inicio = models.CharField(max_length=5, null=True)
    matutino_final = models.CharField(max_length=5, null=True)
    vespertino_inicio = models.CharField(max_length=5, null=True)
    vespertino_final = models.CharField(max_length=5, null=True)
    noturno_inicio = models.CharField(max_length=5, null=True)
    noturno_final = models.CharField(max_length=5, null=True)

    class Meta:
        db_table = 'turnos'