
import hashlib
import re


ALLOWED_DIFFICULTIES = {
    "Beginner",
    "Easy",
    "Medium",
    "Hard",
    "Expert",
}

ALLOWED_CATEGORIES = {
    "MCQ",
    "Technical Q&A",
    "Coding",
    "SQL",
    "Debugging",
    "LLD",
    "HLD",
    "Behavioral / HR",
    "Project-based",
    "Resume-based",
    "Scenario-based",
}

ALLOWED_QUESTION_TYPES = {
    "mcq",
    "conceptual",
    "coding",
    "practical",
    "scenario",
    "debugging",
}

ALLOWED_INTERVIEW_CATEGORIES = ALLOWED_CATEGORIES


def clean_text(value):
    if not isinstance(value, str):
        return ""
    return value.strip()


def normalize_difficulty(value):
    if not isinstance(value, str):
        return None

    lookup = {
        item.casefold(): item
        for item in ALLOWED_DIFFICULTIES
    }
    return lookup.get(value.strip().casefold())


def normalize_category(value):
    if not isinstance(value, str):
        return None

    lookup = {
        item.casefold(): item
        for item in ALLOWED_CATEGORIES
    }
    return lookup.get(value.strip().casefold())


def make_question_id(role, topic, difficulty, category, question):
    normalized = re.sub(
        r"\s+",
        " ",
        question.casefold(),
    ).strip()

    source = (
        f"{role}|{topic}|{difficulty}|{category}|{normalized}"
    )

    digest = hashlib.sha256(
        source.encode("utf-8")
    ).hexdigest()[:24]

    return f"gen-{digest}"


def validate_question(
    item,
    role,
    topic_path,
    difficulty,
    interview_category=None,
):
    if not isinstance(item, dict):
        return None, "Question candidate must be a JSON object."

    canonical_difficulty = normalize_difficulty(difficulty)

    if canonical_difficulty is None:
        return None, f"Unsupported difficulty: {difficulty}"

    requested_category = normalize_category(
        interview_category
        or item.get("interview_category")
    )

    if requested_category is None:
        return None, (
            f"Unsupported interview category: "
            f"{interview_category or item.get('interview_category')}"
        )

    generated_category = normalize_category(
        item.get("interview_category")
    )

    if generated_category != requested_category:
        return None, (
            "Generated interview category does not match "
            f"the requested category: {requested_category}"
        )

    question = clean_text(item.get("question"))
    answer = clean_text(item.get("answer"))
    explanation = clean_text(item.get("explanation"))

    if len(question) < 15:
        return None, "Question is missing or too short."

    if len(answer) < 10:
        return None, "Answer is missing or too short."

    if len(explanation) < 10:
        return None, "Explanation is missing or too short."

    question_type = clean_text(
        item.get("question_type", "conceptual")
    ).casefold()

    if question_type not in ALLOWED_QUESTION_TYPES:
        return None, (
            f"Unsupported question_type: {question_type}"
        )

    raw_options = item.get("options", [])

    if raw_options is None:
        raw_options = []

    if not isinstance(raw_options, list):
        return None, "Options must be a list."

    options = []

    for option in raw_options:
        if not isinstance(option, dict):
            return None, "Each option must be an object."

        option_id = clean_text(
            option.get("option_id")
        ).upper()

        option_text = clean_text(
            option.get("text")
        )

        if not option_id or not option_text:
            return None, "Every option needs an ID and text."

        options.append({
            "option_id": option_id,
            "text": option_text,
        })

    correct_answer = item.get("correct_answer")

    if requested_category == "MCQ":
        if question_type != "mcq":
            return None, "MCQ category requires question_type='mcq'."

        if len(options) != 4:
            return None, "MCQs must contain exactly four options."

        option_ids = [
            option["option_id"]
            for option in options
        ]

        if option_ids != ["A", "B", "C", "D"]:
            return None, "MCQ option IDs must be A, B, C, D in order."

        normalized_options = [
            re.sub(
                r"\s+",
                " ",
                option["text"].casefold(),
            ).strip()
            for option in options
        ]

        if len(set(normalized_options)) != 4:
            return None, "MCQ options must be distinct."

        correct_answer = clean_text(
            correct_answer
        ).upper()

        if correct_answer not in option_ids:
            return None, "MCQ correct_answer must match an option ID."

    else:
        if options:
            return None, (
                f"{requested_category} questions must not contain "
                "MCQ options."
            )

        if correct_answer not in (None, ""):
            return None, (
                "Non-MCQ questions must have correct_answer=null."
            )

        correct_answer = None

    raw_key_points = item.get("key_points", [])

    if not isinstance(raw_key_points, list):
        return None, "key_points must be a list."

    key_points = [
        clean_text(value)
        for value in raw_key_points
        if isinstance(value, str) and clean_text(value)
    ]

    raw_tags = item.get("tags", [])

    if not isinstance(raw_tags, list):
        return None, "tags must be a list."

    tags = [
        clean_text(value)
        for value in raw_tags
        if isinstance(value, str) and clean_text(value)
    ]

    rich_content = item.get("rich_content") or {}

    if not isinstance(rich_content, dict):
        return None, "rich_content must be an object or null."

    scenario = rich_content.get("scenario")
    code = rich_content.get("code")
    table_data = rich_content.get("table_data")
    formula = rich_content.get("formula")

    if scenario is not None and not isinstance(scenario, str):
        return None, "rich_content.scenario must be text or null."

    if code is not None and not isinstance(code, str):
        return None, "rich_content.code must be text or null."

    if formula is not None and not isinstance(formula, str):
        return None, "rich_content.formula must be text or null."

    
    
    if table_data is not None:
        if isinstance(table_data, str) and not table_data.strip():
            table_data = None
        elif table_data == []:
            table_data = None
        elif not isinstance(table_data, dict):
            return None, (
                "table_data must be an object or null; "
                f"received type={type(table_data).__name__}, "
                f"value={repr(table_data)[:300]}"
            )


    if table_data is not None:
        headers = table_data.get("headers")

        rows = table_data.get("rows")

        if not isinstance(headers, list) or not isinstance(rows, list):
            return None, "table_data needs headers and rows lists."

        if not headers or any(
            not isinstance(header, str) or not header.strip()
            for header in headers
        ):
            return None, "Table headers must be non-empty strings."

        if any(not isinstance(row, list) for row in rows):
            return None, "Every table row must be a list."

        if any(len(row) != len(headers) for row in rows):
            return None, (
                "Each table row must match the number of headers."
            )

    topic = " / ".join(topic_path)

    document = {
        "question_id": make_question_id(
            role,
            topic,
            canonical_difficulty,
            requested_category,
            question,
        ),
        "roles": [role],
        "subject_group": topic_path[0] if topic_path else "",
        "topic": topic,
        "difficulty": canonical_difficulty,
        "interview_category": requested_category,
        "experience_levels": [],
        "question_type": question_type,
        "question_style": clean_text(
            item.get("question_style", "Conceptual")
        ) or "Conceptual",
        "question": question,
        "answer": answer,
        "correct_answer": correct_answer,
        "options": options,
        "explanation": explanation,
        "key_points": key_points,
        "tags": tags,
        "rich_content": {
            "scenario": scenario,
            "code": code,
            "table_data": table_data,
            "formula": formula,
        },
        "source": "gemini",
        "syllabus_version": (
            "software_engineering_interview_syllabus_v1"
        ),
        "status": "draft",
    }

    return document, None
