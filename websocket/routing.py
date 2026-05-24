from django.urls import re_path
from .consumers import AppLiveConsumer

websocket_urlpatterns = [
    re_path(r'ws/live/(?P<user_id>[^/.]+)/$', AppLiveConsumer.as_asgi()),
]
