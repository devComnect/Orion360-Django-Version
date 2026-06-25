from django.db import models

class DoorAccessLog(models.Model):
    device_id = models.IntegerField(null=True)
    time = models.IntegerField(null=True)
    event = models.IntegerField(null=True)
    hw_device_id = models.BigIntegerField(null=True)
    identifier_id = models.BigIntegerField(null=True)
    user_id = models.IntegerField(null=True)
    portal_id = models.IntegerField(null=True)
    identification_rule_id = models.IntegerField(null=True)
    card_value = models.CharField(max_length=50, null=True)
    qrcode_value = models.CharField(max_length=50, null=True)
    log_type_id = models.IntegerField(null=True)
    updated_at = models.DateTimeField(null=True)

    class Meta:
        managed = False
        db_table = 'door_access_logs'


class UserAccess(models.Model):
    name = models.CharField(max_length=255, null=True)

    class Meta:
        managed = False
        db_table = 'users'


class DeviceAccess(models.Model):
    name = models.CharField(max_length=255, null=True)

    class Meta:
        managed = False
        db_table = 'devices'