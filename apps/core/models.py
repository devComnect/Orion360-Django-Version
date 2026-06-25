from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    is_portal_admin = models.BooleanField(default=False)
    is_guardian_admin = models.BooleanField(default=False)
    is_nivel2 = models.IntegerField(default=0)
    avatar_seed = models.CharField(max_length=100, null=True, blank=True, default='OrionDefault')

    class Meta:
        db_table = 'core_user'
        verbose_name = 'Usuário'
        verbose_name_plural = 'Usuários'

    def __str__(self):
        return self.username