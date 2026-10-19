
from django.urls import path

from . import views

urlpatterns = [
    path("", views.question_list, name="question-list"),
    path("options/", views.question_options, name="question-options"),
    path(
        "<str:question_id>/",
        views.question_detail,
        name="question-detail",
    ),
]
