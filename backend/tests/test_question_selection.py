from unittest import TestCase
from unittest.mock import MagicMock, patch

from django.test import RequestFactory

from apps.question_bank.views import question_list, question_options


class QuestionSelectionApiTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_options_returns_subject_hierarchy_and_scope_count(self):
        collection = MagicMock()
        collection.count_documents.side_effect = [2, 2]
        collection.distinct.side_effect = [[], [], []]
        collection.aggregate.side_effect = [
            [{"_id": {"subject": "Data Structures", "topic": "Arrays"}, "count": 2}],
            [],
        ]

        request = self.factory.get(
            "/api/questions/options/",
            {"role": "Backend Developer", "subject": "Data Structures", "scope": "all_topics"},
        )
        with patch("apps.question_bank.views.questions_collection", collection):
            response = question_options(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["subjects"], [{
            "subject": "Data Structures",
            "count": 2,
            "topics": [{"topic": "Arrays", "count": 2}],
        }])
        self.assertEqual(response.data["count"], 2)

    def test_selected_topics_are_validated_and_paired_with_subject(self):
        collection = MagicMock()
        collection.distinct.return_value = ["Arrays"]
        collection.count_documents.return_value = 1
        collection.aggregate.side_effect = [[], []]
        collection.find.return_value.sort.return_value.skip.return_value.limit.return_value = []

        request = self.factory.get(
            "/api/questions/",
            [
                ("role", "Backend Developer"),
                ("subject", "Data Structures"),
                ("scope", "selected_topics"),
                ("topics", "Arrays"),
                ("topics", "Trees"),
            ],
        )
        with patch("apps.question_bank.views.questions_collection", collection):
            response = question_list(request)

        self.assertEqual(response.status_code, 400)

    def test_empty_inventory_is_successful_and_never_padded(self):
        collection = MagicMock()
        collection.distinct.return_value = []
        collection.count_documents.return_value = 0
        collection.aggregate.return_value = []
        collection.find.return_value.sort.return_value.skip.return_value.limit.return_value = []

        request = self.factory.get(
            "/api/questions/",
            {"role": "Backend Developer", "subject": "Data Structures", "scope": "all_topics", "limit": 10},
        )
        with patch("apps.question_bank.views.questions_collection", collection):
            response = question_list(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])
