
from django.urls import path

from . import views

urlpatterns = [
    path("", views.question_list, name="question-list"),
    path(
        "<str:question_id>/",
        views.question_detail,
        name="question-detail",
    ),
]
