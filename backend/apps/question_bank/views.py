
import re

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from infrastructure.mongodb.client import db


questions_collection = db["questions"]


def _scope_values(request):
    """Return the validated subject scope, or a DRF error response."""
    has_scope_params = any(
        key in request.query_params for key in ("subject", "scope", "topics")
    )
    if not has_scope_params:
        return None, None

    subject = request.query_params.get("subject", "").strip()
    scope = request.query_params.get("scope", "").strip()
    topics = [topic.strip() for topic in request.query_params.getlist("topics") if topic.strip()]

    if not subject:
        return None, Response({"detail": "subject is required."}, status=400)
    if scope not in {"all_topics", "selected_topics"}:
        return None, Response({"detail": "scope must be all_topics or selected_topics."}, status=400)
    if scope == "selected_topics" and not topics:
        return None, Response({"detail": "topics is required for selected_topics."}, status=400)
    if scope == "all_topics":
        topics = []

    return {"subject": subject, "scope": scope, "topics": topics}, None


def _subject_topics(filters):
    rows = questions_collection.aggregate([
        {"$match": filters},
        {"$group": {
            "_id": {"subject": "$subject_group", "topic": "$topic"},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id.subject": 1, "_id.topic": 1}},
    ])
    subjects = {}
    for row in rows:
        subject = row["_id"].get("subject")
        topic = row["_id"].get("topic")
        if not subject or not topic:
            continue
        entry = subjects.setdefault(subject, {"subject": subject, "count": 0, "topics": []})
        entry["count"] += row["count"]
        entry["topics"].append({"topic": topic, "count": row["count"]})
    return list(subjects.values())


def _apply_scope(filters, scope):
    if not scope:
        return
    filters["subject_group"] = scope["subject"]
    if scope["scope"] == "selected_topics":
        filters["topic"] = {"$in": scope["topics"]}


def _validate_topics(scope, base_filters):
    if not scope or scope["scope"] != "selected_topics":
        return None
    eligible_filters = {**base_filters, "subject_group": scope["subject"]}
    eligible_topics = set(questions_collection.distinct("topic", eligible_filters))
    invalid = [topic for topic in scope["topics"] if topic not in eligible_topics]
    if invalid:
        return Response(
            {"detail": "Topics must belong to the selected subject."},
            status=400,
        )
    return None


def serialize_question(question, include_answer=False):
    question.pop("_id", None)

    if not include_answer:
        question.pop("answer", None)
        question.pop("explanation", None)
        question.pop("key_points", None)

    return question


@api_view(["GET"])
@permission_classes([AllowAny])
def question_options(request):
    role = request.query_params.get("role", "").strip()
    topic = request.query_params.get("topic", "").strip()
    difficulty = request.query_params.get("difficulty", "").strip()
    category = request.query_params.get("category", "").strip()

    scope, error = _scope_values(request)
    if error:
        return error

    filters = {"status": "published"}

    if role:
        filters["roles"] = role
    if topic:
        filters["topic"] = topic
    if difficulty:
        filters["difficulty"] = difficulty
    if category:
        filters["interview_category"] = category

    validation_error = _validate_topics(scope, filters)
    if validation_error:
        return validation_error

    hierarchy_filters = dict(filters)
    hierarchy_filters.pop("topic", None)
    subjects = _subject_topics(hierarchy_filters)
    _apply_scope(filters, scope)

    # Count questions matching every selected filter.
    total = questions_collection.count_documents(filters)

    # For each dropdown, remove its own filter so the user can
    # discover other available options without being trapped.
    topic_filters = {
        key: value for key, value in filters.items()
        if key != "topic"
    }
    category_filters = {
        key: value for key, value in filters.items()
        if key != "interview_category"
    }
    difficulty_filters = {
        key: value for key, value in filters.items()
        if key != "difficulty"
    }

    topics = questions_collection.distinct("topic", topic_filters)
    categories = questions_collection.distinct(
        "interview_category", category_filters
    )
    difficulties = questions_collection.distinct(
        "difficulty", difficulty_filters
    )

    
    topic_counts = list(
        questions_collection.aggregate([
            {"$match": topic_filters},
            {
                "$group": {
                    "_id": "$topic",
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"_id": 1}},
        ])
    )


    return Response({
        "count": total,
        "topics": sorted(value for value in topics if value),
        "categories": sorted(value for value in categories if value),
        "difficulties": sorted(value for value in difficulties if value),
        "topic_counts": [
            {"topic": item["_id"], "count": item["count"]}
            for item in topic_counts
        ],
        "subjects": subjects,
    })



@api_view(["GET"])
@permission_classes([AllowAny])
def question_list(request):
    filters = {"status": "published"}

    role = request.query_params.get("role", "").strip()
    topic = request.query_params.get("topic", "").strip()
    difficulty = request.query_params.get("difficulty", "").strip()
    category = request.query_params.get("category", "").strip()
    search = request.query_params.get("search", "").strip()

    scope, error = _scope_values(request)
    if error:
        return error

    if role:
        filters["roles"] = role

    if topic:
        filters["topic"] = topic

    if difficulty:
        filters["difficulty"] = difficulty

    if category:
        filters["interview_category"] = category

    validation_error = _validate_topics(scope, filters)
    if validation_error:
        return validation_error
    _apply_scope(filters, scope)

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
