from django.urls import include, path

urlpatterns = [
    path("api/", include("apps.common.urls")),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/syllabus/", include("apps.syllabus.urls")),
    path("api/questions/", include("apps.question_bank.urls")),
]