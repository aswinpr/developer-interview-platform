
from datetime import datetime, timezone

from infrastructure.mongodb.client import db

from .gemini_client import GeminiClient
from .prompt_builder import PromptBuilder
from .question_validator import validate_question
from .shared_roles import get_shared_roles

def utc_now():
    return datetime.now(timezone.utc).isoformat()


class QuestionGenerator:
    MIN_REVIEW_SCORE = 80

    def __init__(self):
        self.gemini = GeminiClient()
        self.prompts = PromptBuilder()
        self.collection = db["questions"]

        self.collection.create_index(
            "question_id",
            unique=True,
        )

        self.collection.create_index([
            ("roles", 1),
            ("topic", 1),
            ("difficulty", 1),
            ("interview_category", 1),
        ])

        self.collection.create_index(
            [
                ("roles", 1),
                ("topic", 1),
                ("difficulty", 1),
                ("interview_category", 1),
                ("question_normalized", 1),
            ]
        )

        self.collection.create_index([
            ("topic", 1),
            ("difficulty", 1),
            ("interview_category", 1),
            ("question_normalized", 1),
        ])

    def generate_topic(
        self,
        role,
        topic_path,
        difficulty,
        count=3,
        review=False,
        interview_category="MCQ",
        experience_level=None,
    ):
        if not isinstance(count, int) or count < 1:
            raise ValueError("count must be a positive integer.")

        topic = " / ".join(topic_path)
        shared_roles = get_shared_roles(topic)

        if not shared_roles:
            raise ValueError(
                f"No shared-role mapping configured for topic: {topic}"
            )

        prompt = self.prompts.build_question_prompt(
            role=role,
            topic_path=topic_path,
            difficulty=difficulty,
            count=count,
            experience_level=experience_level,
            interview_category=interview_category,
        )

        result = self.gemini.generate_json(prompt)
        payload = result["data"]

        if isinstance(payload, list):
            candidates = payload
        elif isinstance(payload, dict):
            candidates = payload.get("questions", [])
        else:
            raise ValueError(
                "Gemini returned an unexpected JSON structure."
            )

        if not isinstance(candidates, list):
            raise ValueError(
                "Gemini response must contain a questions list."
            )

        saved = 0
        duplicates = 0
        rejected = 0
        errors = []

        for candidate in candidates:
            document, error = validate_question(
                candidate,
                role,
                topic_path,
                difficulty,
                interview_category=interview_category,
            )

            if error:
                rejected += 1
                errors.append({
                    "reason": error,
                    "question": (
                        candidate.get("question", "")
                        if isinstance(candidate, dict)
                        else ""
                    ),
                })
                continue

            normalized_question = " ".join(
                document["question"].casefold().split()
            )

            # All applicable roles share the same question document.
            document["roles"] = shared_roles
            document["question_normalized"] = normalized_question

            duplicate_filter = {
                "topic": topic,
                "difficulty": document["difficulty"],
                "interview_category": document["interview_category"],
                "question_normalized": normalized_question,
            }

            existing = self.collection.find_one(duplicate_filter)

            if existing:
                # Preserve the existing question and its review/publication state.
                # Do not assign new roles to explicitly rejected or unapproved items.
                existing_review = existing.get("review", {})
                existing_status = existing.get("status")

                is_rejected = existing_status == "rejected"
                explicitly_unapproved = (
                    isinstance(existing_review, dict)
                    and existing_review.get("reviewed") is True
                    and existing_review.get("approved") is False
                )

                if not is_rejected and not explicitly_unapproved:
                    self.collection.update_one(
                        {"_id": existing["_id"]},
                        {
                            "$addToSet": {
                                "roles": {"$each": shared_roles}
                            }
                        },
                    )

                duplicates += 1
                continue

            document["question_normalized"] = (
                normalized_question
            )

            document["generation"] = {
                "provider": result["metadata"].get(
                    "provider", "Google"
                ),
                "model": result["metadata"].get("model"),
                "api_key_index": result["metadata"].get(
                    "api_key_index"
                ),
                "generated_at": utc_now(),
                "generation_attempt": 1,
            }

            if review:
                review_prompt = (
                    self.prompts.build_review_prompt(
                        role=role,
                        topic_path=topic_path,
                        difficulty=difficulty,
                        question=document,
                        interview_category=interview_category,
                    )
                )

                review_result = self.gemini.generate_json(
                    review_prompt,
                    temperature=0.1,
                    max_output_tokens=2048,
                )

                assessment = review_result["data"]

                if not isinstance(assessment, dict):
                    rejected += 1
                    errors.append({
                        "reason": (
                            "Reviewer returned an invalid JSON object."
                        ),
                        "question": document["question"],
                    })
                    continue

                def is_true(field):
                    return assessment.get(field) is True

                raw_score = assessment.get("quality_score")

                if (
                    isinstance(raw_score, bool)
                    or not isinstance(raw_score, int)
                    or not 0 <= raw_score <= 100
                ):
                    raw_score = 0

                raw_issues = assessment.get("issues", [])

                if not isinstance(raw_issues, list):
                    raw_issues = [
                        "Reviewer returned an invalid issues list."
                    ]

                issues = [
                    str(issue).strip()
                    for issue in raw_issues
                    if str(issue).strip()
                ]

                technically_correct = is_true(
                    "technically_correct"
                )
                topic_relevant = is_true("topic_relevant")
                difficulty_match = is_true("difficulty_match")
                curriculum_match = is_true("curriculum_match")
                category_match = is_true("category_match")
                answer_consistent = is_true("answer_consistent")

                approved = (
                    is_true("approved")
                    and technically_correct
                    and topic_relevant
                    and difficulty_match
                    and curriculum_match
                    and category_match
                    and answer_consistent
                    and raw_score >= self.MIN_REVIEW_SCORE
                    and not issues
                )

                document["review"] = {
                    "reviewed": True,
                    "approved": approved,
                    "topic_relevant": topic_relevant,
                    "reviewer": "Gemini",
                    "review_model": (
                        review_result["metadata"].get("model")
                    ),
                    "review_api_key_index": (
                        review_result["metadata"].get(
                            "api_key_index"
                        )
                    ),
                    "quality_score": raw_score,
                    "technically_correct": technically_correct,
                    "difficulty_match": difficulty_match,
                    "curriculum_match": curriculum_match,
                    "category_match": category_match,
                    "answer_consistent": answer_consistent,
                    "issues": issues,
                    "feedback": str(
                        assessment.get("feedback", "")
                    ),
                    "reviewed_at": utc_now(),
                }

                if not approved:
                    rejected += 1
                    errors.append({
                        "reason": (
                            "Question did not pass AI review."
                        ),
                        "question": document["question"],
                        "quality_score": raw_score,
                        "issues": issues,
                    })
                    continue

            document["status"] = "draft"

            try:
                outcome = self.collection.update_one(
                    {
                        "question_id": document["question_id"]
                    },
                    {
                        "$setOnInsert": document
                    },
                    upsert=True,
                )
            except Exception as exc:
                # A concurrent generation run may have inserted
                # the same question ID. Do not overwrite it.
                existing_id = self.collection.find_one(
                    {
                        "question_id": document["question_id"]
                    },
                    {"_id": 1},
                )

                if existing_id:
                    duplicates += 1
                    continue

                raise exc

            if outcome.upserted_id is not None:
                saved += 1
            else:
                duplicates += 1

        return {
            "requested": count,
            "received": len(candidates),
            "saved": saved,
            "duplicates": duplicates,
            "rejected": rejected,
            "errors": errors,
            "model": result["metadata"].get("model"),
            "interview_category": interview_category,
            "topic": topic,
            "role": role,
            "difficulty": difficulty,
        }
