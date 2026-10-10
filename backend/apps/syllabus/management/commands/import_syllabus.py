
import json
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from infrastructure.mongodb.client import db


SYLLABUS_ID = "software_engineering_interview_syllabus_v1"
COLLECTION_NAME = "syllabus"
SOURCE_FILE = (
    Path(settings.BASE_DIR)
    / "data"
    / "software_engineering_interview_syllabus.json"
)


class Command(BaseCommand):
    help = "Import or update the master software engineering interview syllabus."

    def handle(self, *args, **options):
        if not SOURCE_FILE.is_file():
            raise CommandError(
                f"Syllabus JSON file not found: {SOURCE_FILE}"
            )

        try:
            with SOURCE_FILE.open("r", encoding="utf-8") as file:
                syllabus = json.load(file)
        except json.JSONDecodeError as exc:
            raise CommandError(
                f"Invalid JSON at line {exc.lineno}, column {exc.colno}: "
                f"{exc.msg}"
            ) from exc
        except OSError as exc:
            raise CommandError(
                f"Unable to read syllabus file: {exc}"
            ) from exc

        required_fields = [
            "version",
            "name",
            "role_categories",
            "core_syllabus",
            "technology_specific",
            "interview_categories",
            "difficulty_levels",
            "experience_levels",
            "job_description_mapping",
        ]

        missing_fields = [
            field for field in required_fields if field not in syllabus
        ]

        if missing_fields:
            raise CommandError(
                "Syllabus JSON is missing required fields: "
                + ", ".join(missing_fields)
            )

        if not isinstance(syllabus["core_syllabus"], dict):
            raise CommandError("'core_syllabus' must be a JSON object.")

        collection = db[COLLECTION_NAME]
        now = datetime.now(timezone.utc)

        result = collection.update_one(
            {"_id": SYLLABUS_ID},
            {
                "$set": {
                    **syllabus,
                    "source_file": SOURCE_FILE.name,
                    "updated_at": now,
                },
                "$setOnInsert": {
                    "created_at": now,
                },
            },
            upsert=True,
        )

        stored = collection.find_one({"_id": SYLLABUS_ID})

        if not stored:
            raise CommandError(
                "Import finished, but the syllabus document could not be read back."
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Syllabus import completed successfully."
            )
        )
        self.stdout.write(f"Collection: {COLLECTION_NAME}")
        self.stdout.write(f"Document ID: {SYLLABUS_ID}")
        self.stdout.write(
            f"Role categories: {len(stored.get('role_categories', []))}"
        )
        self.stdout.write(
            f"Core subject groups: {len(stored.get('core_syllabus', {}))}"
        )
        self.stdout.write(
            "Technology groups: "
            f"{len(stored.get('technology_specific', {}))}"
        )
        self.stdout.write(
            f"Interview categories: {len(stored.get('interview_categories', []))}"
        )

        if result.upserted_id:
            self.stdout.write("Action: created master syllabus")
        elif result.modified_count:
            self.stdout.write("Action: updated existing master syllabus")
        else:
            self.stdout.write("Action: existing syllabus already up to date")
