import json
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator


@method_decorator(csrf_exempt, name='dispatch')
class LoginView(View):
    def post(self, request):
        try:
            data = json.loads(request.body or '{}')
        except ValueError:
            data = {}

        username = data.get('username', '').strip()
        password = data.get('password', '').strip()

        if not username or not password:
            return JsonResponse({'status': 'error', 'message': 'Credenciais não fornecidas'}, status=400)

        user = authenticate(request, username=username, password=password)
        if not user:
            return JsonResponse({'status': 'error', 'message': 'Usuário ou senha inválidos'}, status=401)

        if not user.is_active:
            return JsonResponse({'status': 'error', 'message': 'Usuário inativo'}, status=403)

        login(request, user)

        return JsonResponse({
            'status': 'success',
            'user': {
                'username': user.username,
                'name': user.get_full_name() or user.username,
                'is_portal_admin': user.is_portal_admin,
                'is_nivel2': user.is_nivel2,
                'avatar_seed': user.avatar_seed,
            }
        })


@method_decorator(csrf_exempt, name='dispatch')
class LogoutView(View):
    def post(self, request):
        logout(request)
        return JsonResponse({'status': 'success'})


class MeView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return JsonResponse({'status': 'error', 'message': 'Não autenticado'}, status=401)
        u = request.user
        return JsonResponse({
            'status': 'success',
            'user': {
                'username': u.username,
                'name': u.get_full_name() or u.username,
                'is_portal_admin': u.is_portal_admin,
                'is_nivel2': u.is_nivel2,
                'avatar_seed': u.avatar_seed,
            }
        })