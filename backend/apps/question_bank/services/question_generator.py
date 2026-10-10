
from infrastructure.mongodb.client import db

from .gemini_client import GeminiClient
from .prompt_builder import PromptBuilder
from .question_validator import validate_question


class QuestionGenerator:
    def __init__(self):
        self.gemini = GeminiClient()
        self.prompts = PromptBuilder()
        self.collection = db["questions"]

        self.collection.create_index("question_id", unique=True)
        self.collection.create_index([
            ("roles", 1),
            ("topic", 1),
            ("difficulty", 1),
        ])

    def generate_topic(
        self,
        role,
        topic_path,
        difficulty,
        count=3,
        review=False,
    ):
        prompt = self.prompts.build_question_prompt(
            role=role,
            topic_path=topic_path,
            difficulty=difficulty,
            count=count,
        )

        result = self.gemini.generate_json(prompt)
        payload = result["data"]

        if isinstance(payload, list):
            candidates = payload
        elif isinstance(payload, dict):
            candidates = payload.get("questions", [])
        else:
            raise ValueError("Gemini returned an unexpected JSON structure.")

        if not isinstance(candidates, list):
            raise ValueError("Gemini response must contain a questions list.")

        saved = 0
        duplicates = 0
        rejected = 0
        errors = []

        print(f"\n[DEBUG] Role: {role}")
        print(f"[DEBUG] Topic: {' / '.join(topic_path)}")
        print(f"[DEBUG] Difficulty: {difficulty}")
        print(f"[DEBUG] Requested questions: {count}")
        print(f"[DEBUG] Gemini response type: {type(payload).__name__}")
        print(f"[DEBUG] Candidates received: {len(candidates)}")
        print(f"[DEBUG] Gemini model: {result.get('metadata', {}).get('model')}")

        for candidate in candidates:
            document, error = validate_question(
                candidate,
                role,
                topic_path,
                difficulty,
            )

            if error:
                rejected += 1
                errors.append(error)
                continue

            # Exact duplicate check within the same role and topic.
            existing = self.collection.find_one({
                "roles": role,
                "topic": document["topic"],
                "difficulty": difficulty,
                "question_normalized": document["question"].casefold(),
            })

            if existing:
                duplicates += 1
                continue

            document["question_normalized"] = (
                document["question"].casefold()
            )

            if review:
                review_prompt = self.prompts.build_review_prompt(
                    role,
                    topic_path,
                    difficulty,
                    document,
                )

                review_result = self.gemini.generate_json(
                    review_prompt,
                    temperature=0.1,
                    max_output_tokens=1024,
                )

                assessment = review_result["data"]

                if not isinstance(assessment, dict):
                    rejected += 1
                    errors.append("Review returned an invalid structure.")
                    continue

                approved = (
                    assessment.get("approved") is True
                    and assessment.get("topic_relevant") is True
                    and assessment.get("technically_correct") is True
                )

                document["review"] = {
                    "approved": approved,
                    "feedback": str(
                        assessment.get("feedback", "")
                    ),
                    "model": review_result["metadata"]["model"],
                }

                if not approved:
                    rejected += 1
                    continue

            # Keep generated content unpublished for human review.
            document["status"] = "draft"

            outcome = self.collection.update_one(
                {"question_id": document["question_id"]},
                {"$setOnInsert": document},
                upsert=True,
            )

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
            "model": result["metadata"]["model"],
        }
