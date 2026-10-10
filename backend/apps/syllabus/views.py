
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from infrastructure.mongodb.client import db


SYLLABUS_ID = "software_engineering_interview_syllabus_v1"


def get_syllabus():
    syllabus = db["syllabus"].find_one({"_id": SYLLABUS_ID})

    if not syllabus:
        return None

    # MongoDB's internal ID is not needed by the frontend.
    syllabus.pop("_id", None)
    return syllabus


@api_view(["GET"])
@permission_classes([AllowAny])
def syllabus_overview(request):
    syllabus = get_syllabus()

    if syllabus is None:
        return Response(
            {"detail": "The master syllabus has not been imported."},
            status=404,
        )

    return Response({
        "version": syllabus.get("version"),
        "name": syllabus.get("name"),
        "description": syllabus.get("description"),
        "role_categories": syllabus.get("role_categories", []),
        "interview_categories": syllabus.get("interview_categories", []),
        "difficulty_levels": syllabus.get("difficulty_levels", []),
        "experience_levels": syllabus.get("experience_levels", []),
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def syllabus_roles(request):
    syllabus = get_syllabus()

    if syllabus is None:
        return Response(
            {"detail": "The master syllabus has not been imported."},
            status=404,
        )

    return Response({
        "roles": syllabus.get("role_categories", []),
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def syllabus_topics(request):
    syllabus = get_syllabus()

    if syllabus is None:
        return Response(
            {"detail": "The master syllabus has not been imported."},
            status=404,
        )

    return Response({
        "core_syllabus": syllabus.get("core_syllabus", {}),
        "technology_specific": syllabus.get("technology_specific", {}),
    })
