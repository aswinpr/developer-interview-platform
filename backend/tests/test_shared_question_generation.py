
import unittest
from unittest.mock import MagicMock, patch

from apps.question_bank.services.question_generator import QuestionGenerator


class SharedQuestionGenerationTests(unittest.TestCase):
    def setUp(self):
        self.generator = QuestionGenerator.__new__(QuestionGenerator)
        self.generator.gemini = MagicMock()
        self.generator.prompts = MagicMock()
        self.generator.collection = MagicMock()

        self.generator.MIN_REVIEW_SCORE = 80

    def test_new_question_uses_shared_roles_and_is_saved_as_draft(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.gemini.generate_json.return_value = {
            "data": [candidate],
            "metadata": {
                "provider": "Google",
                "model": "mock-model",
                "api_key_index": 1,
            },
        }

        self.generator.collection.find_one.return_value = None
        self.generator.collection.update_one.return_value = MagicMock(
            upserted_id="mock-id"
        )

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=False,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 1)
        self.assertEqual(result["duplicates"], 0)

        self.generator.collection.update_one.assert_called_once()
        args, kwargs = self.generator.collection.update_one.call_args
        inserted_document = args[1]["$setOnInsert"]

        self.assertEqual(inserted_document["roles"], shared_roles)
        self.assertEqual(inserted_document["status"], "draft")
        self.assertEqual(
            inserted_document["topic"],
            "Django / Project Structure",
        )

        self.assertTrue(kwargs["upsert"])

    
    def test_exact_duplicate_is_not_inserted_again(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.gemini.generate_json.return_value = {
            "data": [candidate],
            "metadata": {
                "provider": "Google",
                "model": "mock-model",
                "api_key_index": 1,
            },
        }

        # Simulate an existing, published exact duplicate.
        self.generator.collection.find_one.return_value = {
            "_id": "existing-question-id",
            "status": "published",
            "review": {"reviewed": True, "approved": True},
        }

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=False,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 0)
        self.assertEqual(result["duplicates"], 1)

        # An exact duplicate must not be inserted again.
        self.generator.collection.update_one.assert_called_once()

        args, kwargs = self.generator.collection.update_one.call_args

        self.assertEqual(args[0], {"_id": "existing-question-id"})
        self.assertIn("$addToSet", args[1])
        self.assertEqual(
            args[1]["$addToSet"]["roles"]["$each"],
            shared_roles,
        )
        self.assertTrue(kwargs.get("upsert", False) is False)

    
    def _run_duplicate_case(self, existing):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.gemini.generate_json.return_value = {
            "data": [candidate],
            "metadata": {
                "provider": "Google",
                "model": "mock-model",
                "api_key_index": 1,
            },
        }
        self.generator.collection.find_one.return_value = existing

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=False,
                interview_category="Technical Q&A",
            )

        return result, shared_roles

    def test_published_duplicate_preserves_review_and_status(self):
        existing_review = {
            "reviewed": True,
            "approved": True,
            "quality_score": 95,
            "feedback": "Looks good",
        }
        existing = {
            "_id": "published-id",
            "status": "published",
            "review": existing_review,
        }

        result, shared_roles = self._run_duplicate_case(existing)

        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["saved"], 0)

        args, _ = self.generator.collection.update_one.call_args
        self.assertEqual(args[0], {"_id": "published-id"})

        # Only roles may be changed by duplicate handling.
        update = args[1]
        self.assertEqual(
            set(update.keys()),
            {"$addToSet"},
        )
        self.assertEqual(
            update["$addToSet"]["roles"]["$each"],
            shared_roles,
        )

        # The update must not overwrite status or review metadata.
        self.assertEqual(existing["status"], "published")
        self.assertEqual(existing["review"], existing_review)

    def test_rejected_duplicate_is_not_updated(self):
        existing = {
            "_id": "rejected-id",
            "status": "rejected",
            "roles": ["Backend Developer"],
            "review": {
                "reviewed": True,
                "approved": False,
                "feedback": "Incorrect answer",
            },
        }

        result, _ = self._run_duplicate_case(existing)

        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["saved"], 0)
        self.generator.collection.update_one.assert_not_called()

    def test_explicitly_unapproved_duplicate_is_not_updated(self):
        existing = {
            "_id": "unapproved-id",
            "status": "draft",
            "roles": ["Backend Developer"],
            "review": {
                "reviewed": True,
                "approved": False,
                "feedback": "Needs correction",
            },
        }

        result, _ = self._run_duplicate_case(existing)

        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["saved"], 0)
        self.generator.collection.update_one.assert_not_called()

    
    def test_review_approved_question_is_saved_as_draft(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        assessment = {
            "approved": True,
            "technically_correct": True,
            "topic_relevant": True,
            "difficulty_match": True,
            "curriculum_match": True,
            "category_match": True,
            "answer_consistent": True,
            "quality_score": 95,
            "issues": [],
            "feedback": "Accurate and relevant.",
        }

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.prompts.build_review_prompt.return_value = "review prompt"

        self.generator.gemini.generate_json.side_effect = [
            {
                "data": [candidate],
                "metadata": {
                    "provider": "Google",
                    "model": "mock-model",
                    "api_key_index": 1,
                },
            },
            {
                "data": assessment,
                "metadata": {
                    "provider": "Google",
                    "model": "mock-review-model",
                    "api_key_index": 1,
                },
            },
        ]

        self.generator.collection.find_one.return_value = None
        self.generator.collection.update_one.return_value = MagicMock(
            upserted_id="mock-id"
        )

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=True,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 1)
        self.assertEqual(result["rejected"], 0)
        self.assertEqual(result["duplicates"], 0)

        self.generator.collection.update_one.assert_called_once()
        args, kwargs = self.generator.collection.update_one.call_args
        document = args[1]["$setOnInsert"]

        self.assertEqual(document["status"], "draft")
        self.assertEqual(document["roles"], shared_roles)
        self.assertTrue(document["review"]["reviewed"])
        self.assertTrue(document["review"]["approved"])
        self.assertEqual(document["review"]["quality_score"], 95)
        self.assertEqual(document["review"]["review_model"], "mock-review-model")
        self.assertTrue(kwargs["upsert"])

    
    def test_review_rejected_question_is_not_saved(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        assessment = {
            "approved": False,
            "technically_correct": False,
            "topic_relevant": True,
            "difficulty_match": True,
            "curriculum_match": True,
            "category_match": True,
            "answer_consistent": False,
            "quality_score": 45,
            "issues": ["Answer contains a technical error."],
            "feedback": "The answer needs correction.",
        }

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.prompts.build_review_prompt.return_value = "review prompt"

        self.generator.gemini.generate_json.side_effect = [
            {
                "data": [candidate],
                "metadata": {
                    "provider": "Google",
                    "model": "mock-model",
                    "api_key_index": 1,
                },
            },
            {
                "data": assessment,
                "metadata": {
                    "provider": "Google",
                    "model": "mock-review-model",
                    "api_key_index": 1,
                },
            },
        ]

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.collection.find_one.return_value = None

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=True,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 0)
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(result["duplicates"], 0)
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(
            result["errors"][0]["reason"],
            "Question did not pass AI review.",
        )

        # The rejected candidate must never be inserted.
        self.generator.collection.update_one.assert_not_called()

    
    def test_review_score_below_80_is_rejected(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        assessment = {
            "approved": True,
            "technically_correct": True,
            "topic_relevant": True,
            "difficulty_match": True,
            "curriculum_match": True,
            "category_match": True,
            "answer_consistent": True,
            "quality_score": 79,
            "issues": [],
            "feedback": "All checks pass, but the score is below threshold.",
        }

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.prompts.build_review_prompt.return_value = "review prompt"

        self.generator.gemini.generate_json.side_effect = [
            {
                "data": [candidate],
                "metadata": {
                    "provider": "Google",
                    "model": "mock-model",
                    "api_key_index": 1,
                },
            },
            {
                "data": assessment,
                "metadata": {
                    "provider": "Google",
                    "model": "mock-review-model",
                    "api_key_index": 1,
                },
            },
        ]

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.collection.find_one.return_value = None

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=True,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 0)
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(result["duplicates"], 0)
        self.generator.collection.update_one.assert_not_called()

    
    def test_invalid_review_response_is_not_saved(self):
        topic_path = ["Django", "Project Structure"]

        candidate = {
            "question": (
                "Explain the difference between a Django project "
                "and a Django app."
            ),
            "answer": (
                "A project configures the website; an app provides "
                "a reusable unit of functionality."
            ),
            "explanation": (
                "Projects contain settings and URL configuration, "
                "while apps organize related features."
            ),
            "question_type": "conceptual",
            "interview_category": "Technical Q&A",
            "options": [],
            "correct_answer": None,
            "key_points": [],
            "tags": [],
            "rich_content": {},
        }

        self.generator.prompts.build_question_prompt.return_value = "prompt"
        self.generator.prompts.build_review_prompt.return_value = "review prompt"

        self.generator.gemini.generate_json.side_effect = [
            {
                "data": [candidate],
                "metadata": {
                    "provider": "Google",
                    "model": "mock-model",
                    "api_key_index": 1,
                },
            },
            {
                "data": ["invalid reviewer response"],
                "metadata": {
                    "provider": "Google",
                    "model": "mock-review-model",
                    "api_key_index": 1,
                },
            },
        ]

        shared_roles = [
            "Software Developer",
            "Software Engineer",
            "Backend Developer",
            "Full Stack Developer",
            "Python/Django Developer",
        ]

        self.generator.collection.find_one.return_value = None

        with patch(
            "apps.question_bank.services.question_generator.get_shared_roles",
            return_value=shared_roles,
        ):
            result = self.generator.generate_topic(
                role="Python/Django Developer",
                topic_path=topic_path,
                difficulty="Beginner",
                count=1,
                review=True,
                interview_category="Technical Q&A",
            )

        self.assertEqual(result["saved"], 0)
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(result["duplicates"], 0)
        self.assertEqual(
            result["errors"][0]["reason"],
            "Reviewer returned an invalid JSON object.",
        )
        self.generator.collection.update_one.assert_not_called()




if __name__ == "__main__":
    unittest.main()
