from django.db import models


class ServiceOrder(models.Model):
    service_id = models.BigIntegerField(primary_key=True, db_column='SERVICEID')
    dg_user_id = models.IntegerField(null=True, db_column='DGUSERID')
    svc_order_triagem = models.DateTimeField(null=True, db_column='SVC_ORDER_TRIAGEM')
    service_order_sts = models.IntegerField(null=True, db_column='SERVICE_ORDER_STS')

    class Meta:
        managed = False
        db_table = 'SERVICE_ORDER'


class EventFault(models.Model):
    sms_return = models.CharField(max_length=110, null=True, db_column='SMS_RETURN')
    service_id = models.IntegerField(null=True, db_column='SERVICEID')
    time_sla = models.DateTimeField(null=True, db_column='TIME_SLA')
    product_id = models.CharField(max_length=45, null=True, db_column='PRODUCTID')

    class Meta:
        managed = False
        db_table = 'EVENT_FAULT'