from django.contrib import admin

from .models import ChatMessage, ClientAccount, ClientTask

admin.site.register(ClientAccount)
admin.site.register(ClientTask)
admin.site.register(ChatMessage)
