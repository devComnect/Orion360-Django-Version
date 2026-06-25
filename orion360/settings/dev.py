from .base import *
from decouple import config, Csv

DEBUG = True

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost', cast=Csv())


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    },
    'door_access': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DOOR_DB_NAME', default='AccessDoors'),
        'USER': config('DOOR_DB_USER', default=''),
        'PASSWORD': config('DOOR_DB_PASSWORD', default=''),
        'HOST': config('DOOR_DB_HOST', default='172.16.30.50'),
        'PORT': config('DOOR_DB_PORT', default='3306'),
        'OPTIONS': {'connect_timeout': 5},
        'TEST': {'NAME': None},
    },
    'delgrande': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DELGRANDE_DB_NAME', default='del_grande'),
        'USER': config('DELGRANDE_DB_USER', default=''),
        'PASSWORD': config('DELGRANDE_DB_PASSWORD', default=''),
        'HOST': config('DELGRANDE_DB_HOST', default='172.16.30.40'),
        'PORT': config('DELGRANDE_DB_PORT', default='3306'),
        'OPTIONS': {'connect_timeout': 5},
        'TEST': {'NAME': None},
    },
}

DATABASE_ROUTERS = ['apps.core.db_router.ExternalDatabaseRouter']