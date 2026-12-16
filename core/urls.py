from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name="home"),
    path("track/", views.track, name="track"),
    path("track/<str:number>/", views.tracking_page, name="tracking-page"),
    path("track/<str:number>/status/", views.status, name="status"),
]
