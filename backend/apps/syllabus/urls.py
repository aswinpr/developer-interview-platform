
from django.urls import path

from . import views


urlpatterns = [
    path("", views.syllabus_overview, name="syllabus-overview"),
    path("roles/", views.syllabus_roles, name="syllabus-roles"),
    path("topics/", views.syllabus_topics, name="syllabus-topics"),
]
