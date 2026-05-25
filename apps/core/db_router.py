EXTERNAL_DATABASES = {'door_access', 'delgrande'}

EXTERNAL_APP_LABELS = {
    'door_access': 'door_access',
    'delgrande': 'delgrande',
}

class ExternalDatabaseRouter:
    def db_for_read(self, model, **hints):
        if model._meta.app_label in EXTERNAL_APP_LABELS:
            return EXTERNAL_APP_LABELS[model._meta.app_label]
        return 'default'

    def db_for_write(self, model, **hints):
        if model._meta.app_label in EXTERNAL_APP_LABELS:
            return None  # externas são read-only
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        return True

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if db in EXTERNAL_DATABASES:
            return False  # nunca migra nos bancos externos
        if app_label in EXTERNAL_APP_LABELS:
            return False
        return db == 'default'