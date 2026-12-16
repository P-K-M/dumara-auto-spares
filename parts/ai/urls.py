from django.urls import path
from . import views

app_name = "dumara_ai"

urlpatterns = [
    path("chat/", views.chat, name="chat"),
    path("catalogue-search/", views.catalogue_search, name="catalogue_search"),
]
