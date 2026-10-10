
import re

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from infrastructure.mongodb.client import db


questions_collection = db["questions"]


def serialize_question(question, include_answer=False):
    question.pop("_id", None)

    if not include_answer:
        question.pop("answer", None)
        question.pop("explanation", None)
        question.pop("key_points", None)

    return question


@api_view(["GET"])
@permission_classes([AllowAny])
def question_list(request):
    filters = {"status": "published"}

    role = request.query_params.get("role", "").strip()
    topic = request.query_params.get("topic", "").strip()
    difficulty = request.query_params.get("difficulty", "").strip()
    category = request.query_params.get("category", "").strip()
    search = request.query_params.get("search", "").strip()

    if role:
        filters["roles"] = role

    if topic:
        filters["topic"] = topic

    if difficulty:
        filters["difficulty"] = difficulty

    if category:
        filters["interview_category"] = category

    if search:
        safe_search = re.escape(search)
        filters["$or"] = [
            {"question": {"$regex": safe_search, "$options": "i"}},
            {"topic": {"$regex": safe_search, "$options": "i"}},
            {"tags": {"$regex": safe_search, "$options": "i"}},
        ]

    try:
        limit = min(
            max(int(request.query_params.get("limit", 20)), 1),
            100,
        )
        offset = max(
            int(request.query_params.get("offset", 0)),
            0,
        )
    except (TypeError, ValueError):
        return Response(
            {"detail": "limit and offset must be valid integers."},
            status=400,
        )

    total = questions_collection.count_documents(filters)

    cursor = (
        questions_collection.find(filters, {"_id": 0})
        .sort("question_id", 1)
        .skip(offset)
        .limit(limit)
    )

    return Response({
        "count": total,
        "limit": limit,
        "offset": offset,
        "results": [
            serialize_question(question)
            for question in cursor
        ],
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def question_detail(request, question_id):
    question = questions_collection.find_one(
        {
            "question_id": question_id,
            "status": "published",
        },
        {"_id": 0},
    )

    if question is None:
        return Response(
            {"detail": "Question not found."},
            status=404,
        )

    return Response(
        serialize_question(question, include_answer=True)
    )
