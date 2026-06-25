from django.apps import AppConfig


class TasksConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tasks"

    def ready(self):
        import os
        if os.environ.get("RUN_MAIN") != "true":
            return
        from apps.tasks.scheduler import start
        start()