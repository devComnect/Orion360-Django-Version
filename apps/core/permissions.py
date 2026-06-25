from functools import wraps
from django.http import JsonResponse


def portal_admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_portal_admin:
            return JsonResponse({'status': 'error', 'message': 'Acesso negado'}, status=403)
        return view_func(request, *args, **kwargs)
    return wrapper


def nivel2_required(nivel: int = 1):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({'status': 'error', 'message': 'Não autenticado'}, status=401)
            if request.user.is_nivel2 < nivel and not request.user.is_portal_admin:
                return JsonResponse({'status': 'error', 'message': 'Acesso negado'}, status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator