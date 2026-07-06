from django.urls import path
from apps.okrs.views import OkrsDataView, MetasView

urlpatterns = [
    path('data/', OkrsDataView.as_view(), name='okrs-data'),
    path('metas/', MetasView.as_view(), name='okrs-metas'),
]