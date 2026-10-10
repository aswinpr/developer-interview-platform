
import hashlib
import re


ALLOWED_DIFFICULTIES = {
    "beginner",
    "intermediate",
    "advanced",
}

ALLOWED_QUESTION_TYPES = {
    "conceptual",
    "coding",
    "practical",
    "scenario",
}

ALLOWED_CATEGORIES = {
    "technical",
    "behavioral",
    "situational",
    "problem_solving",
}


def clean_text(value):
    return re.sub(r"\s+", " ", value).strip()


def make_question_id(role, topic, difficulty, question):
    raw = "|".join([
        role.casefold(),
        topic.casefold(),
        difficulty.casefold(),
        clean_text(question).casefold(),
    ])
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
    return f"gen-{digest}"


def validate_question(item, role, topic_path, difficulty):
    if not isinstance(item, dict):
        return None, "Question must be a JSON object."

    if difficulty not in ALLOWED_DIFFICULTIES:
        return None, "Unsupported difficulty."

    for field in ("question", "answer", "explanation"):
        if not isinstance(item.get(field), str) or not item[field].strip():
            return None, f"Missing or invalid field: {field}"

    question_text = clean_text(item["question"])
    answer = item["answer"].strip()
    explanation = item["explanation"].strip()

    if len(question_text) < 15:
        return None, "Question is too short."

    if len(answer) < 10:
        return None, "Answer is too short."

    if len(explanation) < 10:
        return None, "Explanation is too short."

    question_type = str(
        item.get("question_type", "conceptual")
    ).strip().lower()

    if question_type not in ALLOWED_QUESTION_TYPES:
        question_type = "conceptual"

    category = str(
        item.get("interview_category", "technical")
    ).strip().lower()

    if category not in ALLOWED_CATEGORIES:
        category = "technical"

    key_points = item.get("key_points", [])
    if not isinstance(key_points, list):
        return None, "key_points must be a list."

    tags = item.get("tags", [])
    if not isinstance(tags, list):
        return None, "tags must be a list."

    topic = " / ".join(topic_path)

    document = {
        "question_id": make_question_id(
            role, topic, difficulty, question_text
        ),
        "roles": [role],
        "subject_group": topic_path[0],
        "topic": topic,
        "difficulty": difficulty,
        "interview_category": category,
        "experience_levels": [],
        "question_type": question_type,
        "question": question_text,
        "answer": answer,
        "explanation": explanation,
        "key_points": [
            point.strip()
            for point in key_points
            if isinstance(point, str) and point.strip()
        ],
        "tags": [
            tag.strip().lower()
            for tag in tags
            if isinstance(tag, str) and tag.strip()
        ],
        "source": "gemini",
        "syllabus_version": "software_engineering_interview_syllabus_v1",
        "status": "draft",
    }

    return document, None
