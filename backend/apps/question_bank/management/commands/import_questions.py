
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from infrastructure.mongodb.client import db


class Command(BaseCommand):
    help = "Import question-bank seed data into MongoDB."

    def handle(self, *args, **options):
        # import_questions.py is inside:
        # backend/apps/question_bank/management/commands/
        backend_dir = Path(__file__).resolve().parents[4]
        seed_path = backend_dir / "data" / "question_bank_seed.json"

        if not seed_path.exists():
            raise CommandError(
                f"Question seed file not found: {seed_path}"
            )

        try:
            with seed_path.open("r", encoding="utf-8") as file:
                questions = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(
                f"Could not read question seed file: {exc}"
            ) from exc

        if not isinstance(questions, list):
            raise CommandError("The seed file must contain a JSON list.")

        required_fields = {
            "question_id",
            "roles",
            "subject_group",
            "topic",
            "difficulty",
            "interview_category",
            "question",
            "answer",
            "status",
        }

        ids = [item.get("question_id") for item in questions if isinstance(item, dict)]

        if len(ids) != len(questions):
            raise CommandError("Every item must be a JSON object.")

        if any(not question_id for question_id in ids):
            raise CommandError("Every question must have a question_id.")

        if len(ids) != len(set(ids)):
            raise CommandError("Duplicate question_id values found in seed file.")

        collection = db["questions"]
        collection.create_index("question_id", unique=True)
        collection.create_index([
            ("status", 1),
            ("roles", 1),
            ("topic", 1),
            ("difficulty", 1),
        ])

        for item in questions:
            missing = required_fields - item.keys()
            if missing:
                raise CommandError(
                    f"{item['question_id']} is missing fields: "
                    f"{', '.join(sorted(missing))}"
                )

            if not isinstance(item["roles"], list):
                raise CommandError(
                    f"roles must be a list for {item['question_id']}"
                )

            collection.update_one(
                {"question_id": item["question_id"]},
                {"$set": item},
                upsert=True,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported or updated {len(questions)} questions."
            )
        )
