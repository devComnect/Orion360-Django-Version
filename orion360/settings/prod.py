from .base import *

DEBUG = False

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT', default='5432'),
        'CONN_MAX_AGE': 60,
    },
    'door_access': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DOOR_DB_NAME'),
        'USER': config('DOOR_DB_USER'),
        'PASSWORD': config('DOOR_DB_PASSWORD'),
        'HOST': config('DOOR_DB_HOST'),
        'PORT': config('DOOR_DB_PORT', default='3306'),
        'OPTIONS': {'connect_timeout': 5},
        'TEST': {'NAME': None},
    },
    'delgrande': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DELGRANDE_DB_NAME'),
        'USER': config('DELGRANDE_DB_USER'),
        'PASSWORD': config('DELGRANDE_DB_PASSWORD'),
        'HOST': config('DELGRANDE_DB_HOST'),
        'PORT': config('DELGRANDE_DB_PORT', default='3306'),
        'OPTIONS': {'connect_timeout': 5},
        'TEST': {'NAME': None},
    },
}

DATABASE_ROUTERS = ['apps.core.db_router.ExternalDatabaseRouter']

SECURE_HSTS_SECONDS = 3600
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True