
import os
import time

from django.core.management.base import BaseCommand, CommandError

from infrastructure.mongodb.client import db
from apps.question_bank.services.question_generator import QuestionGenerator


SYLLABUS_ID = "software_engineering_interview_syllabus_v1"


def normalize_text(value):
    return " ".join(str(value).split())


def get_node_label(node):
    if not isinstance(node, dict):
        return None

    for key in (
        "name", "title", "topic", "subject", "group",
        "technology", "category", "label",
    ):
        value = node.get(key)
        if isinstance(value, str) and value.strip():
            return normalize_text(value)

    return None


METADATA_KEYS = {
    "description", "version", "id", "code", "order",
    "count", "duration", "marks", "weight", "url",
}

LABEL_KEYS = {
    "name", "title", "topic", "subject", "group",
    "technology", "category", "label",
}

CHILD_KEYS = {
    "topics", "subtopics", "subjects", "chapters",
    "sections", "concepts", "subsections", "units",
    "modules", "items",
}


def extract_topics(section):
    results = {}

    def walk(node, path=(), parent_key=""):
        if isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    value = normalize_text(item)
                    if value:
                        topic_path = path + (value,)
                        results[" / ".join(topic_path)] = topic_path
                elif isinstance(item, (dict, list)):
                    walk(item, path, parent_key)
            return

        if not isinstance(node, dict):
            return

        label = get_node_label(node)
        current_path = path + (label,) if label else path
        has_children = False

        for key, value in node.items():
            if key.lower() in METADATA_KEYS or key in LABEL_KEYS:
                continue

            if not isinstance(value, (dict, list)):
                continue

            has_children = True

            if key.lower() in CHILD_KEYS:
                walk(value, current_path, key)
            else:
                walk(value, current_path + (normalize_text(key),), key)

        if label and not has_children and current_path:
            results[" / ".join(current_path)] = current_path

    walk(section)
    return list(results.values())


class Command(BaseCommand):
    help = "Generate interview questions from the master syllabus using Gemini."

    def add_arguments(self, parser):
        parser.add_argument("--role", default=None)
        parser.add_argument(
            "--difficulty",
            choices=["beginner", "intermediate", "advanced"],
            default="beginner",
        )
        parser.add_argument("--per-topic", type=int, default=3)
        parser.add_argument("--limit-topics", type=int, default=0)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--review", action="store_true")
        parser.add_argument("--delay", type=float, default=1.0)

    def handle(self, *args, **options):
        if not 1 <= options["per_topic"] <= 20:
            raise CommandError("--per-topic must be between 1 and 20.")

        syllabus = db["syllabus"].find_one({"_id": SYLLABUS_ID})

        if not syllabus:
            raise CommandError("Master syllabus not found in MongoDB.")

        roles = []
        for role in syllabus.get("role_categories", []):
            if isinstance(role, str):
                roles.append(role)
            elif isinstance(role, dict):
                label = get_node_label(role)
                if label:
                    roles.append(label)

        if options["role"]:
            roles = [
                role for role in roles
                if role.casefold() == options["role"].casefold()
            ]

            if not roles:
                raise CommandError(
                    "Role not found in the master syllabus."
                )

        topics = []
        for section_name in ("core_syllabus", "technology_specific"):
            for topic_path in extract_topics(
                syllabus.get(section_name, {})
            ):
                if topic_path not in topics:
                    topics.append(topic_path)

        if not topics:
            raise CommandError("No topics found in the master syllabus.")

        if options["limit_topics"]:
            topics = topics[:options["limit_topics"]]

        self.stdout.write(
            f"Roles: {len(roles)} | Topics: {len(topics)}"
        )

        if options["dry_run"]:
            for index, topic in enumerate(topics, start=1):
                self.stdout.write(f"{index}. {' / '.join(topic)}")

            self.stdout.write("Dry run only; no API calls or database writes.")
            return

        generator = QuestionGenerator()
        totals = {
            "saved": 0,
            "duplicates": 0,
            "rejected": 0,
            "failed_topics": 0,
        }

        for role in roles:
            for topic_path in topics:
                topic = " / ".join(topic_path)

                existing_count = db["questions"].count_documents({
                    "roles": role,
                    "topic": topic,
                    "difficulty": options["difficulty"],
                })

                needed = max(
                    0,
                    options["per_topic"] - existing_count,
                )

                if needed == 0:
                    continue

                try:
                    result = generator.generate_topic(
                        role=role,
                        topic_path=topic_path,
                        difficulty=options["difficulty"],
                        count=needed,
                        review=options["review"],
                    )

                    for key in ("saved", "duplicates", "rejected"):
                        totals[key] += result[key]

                    self.stdout.write(
                        f"{role} | {topic}: "
                        f"saved {result['saved']}, "
                        f"duplicates {result['duplicates']}, "
                        f"rejected {result['rejected']}"
                    )

                except Exception as exc:
                    totals["failed_topics"] += 1
                    self.stderr.write(
                        self.style.ERROR(
                            f"Failed: {role} | {topic}: {exc}"
                        )
                    )

                time.sleep(max(0, options["delay"]))

        self.stdout.write(self.style.SUCCESS(
            f"Finished. Saved: {totals['saved']}; "
            f"duplicates: {totals['duplicates']}; "
            f"rejected: {totals['rejected']}; "
            f"failed topics: {totals['failed_topics']}."
        ))
