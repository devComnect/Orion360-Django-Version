from decouple import config

settings_module = config('DJANGO_SETTINGS_MODULE', default='orion360.settings.dev')

if 'prod' in settings_module:
    from .prod import *
else:
    from .dev import *