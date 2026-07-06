from django.http import JsonResponse


class AuthRequiredMiddleware:
    EXEMPT_PREFIXES = ('/api/auth/', '/admin/', '/api/insights/monitor/')

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        is_api = path.startswith('/api/')
        is_exempt = any(path.startswith(p) for p in self.EXEMPT_PREFIXES)

        if is_api and not is_exempt and not request.user.is_authenticated:
            return JsonResponse({'status': 'error', 'message': 'Autenticação necessária'}, status=401)

        return self.get_response(request)