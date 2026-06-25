from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout


@method_decorator(csrf_exempt, name='dispatch')
class BaseApiView(View):
    pass


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return _redirect_by_role(user)
        return render(request, 'pages/login.html', {'error': 'Usuário ou senha inválidos'})

    return render(request, 'pages/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


def _redirect_by_role(user):
    if user.is_portal_admin:
        return redirect('insights')
    return redirect('agente_painel')