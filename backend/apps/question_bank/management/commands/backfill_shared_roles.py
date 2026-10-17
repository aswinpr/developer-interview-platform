
from django.core.management.base import BaseCommand

from infrastructure.mongodb.client import db
from apps.question_bank.services.shared_roles import get_shared_roles


class Command(BaseCommand):
    help = "Backfill shared role assignments on existing questions."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Apply the role updates. Without this flag, only preview them.",
        )

    def handle(self, *args, **options):
        collection = db["questions"]
        apply_changes = options["apply"]

        scanned = 0
        changed = 0
        unchanged = 0
        missing_topic = 0

        cursor = collection.find(
            {},
            {"_id": 1, "topic": 1, "roles": 1},
        )

        for question in cursor:
            scanned += 1
            topic = question.get("topic")

            if not isinstance(topic, str) or not topic.strip():
                missing_topic += 1
                continue

            inferred_roles = get_shared_roles(topic)
            existing_roles = question.get("roles", [])

            if not isinstance(existing_roles, list):
                existing_roles = []

            # Preserve existing assignments while adding shared roles.
            merged_roles = list(existing_roles)

            existing_role_keys = {
                role.casefold()
                for role in existing_roles
                if isinstance(role, str)
            }

            for role in inferred_roles:
                if role.casefold() not in existing_role_keys:
                    merged_roles.append(role)
                    existing_role_keys.add(role.casefold())

            if merged_roles == existing_roles:
                unchanged += 1
                continue

            changed += 1

            if apply_changes:
                collection.update_one(
                    {"_id": question["_id"]},
                    {"$set": {"roles": merged_roles}},
                )

            if changed <= 10:
                self.stdout.write(
                    f"{'UPDATED' if apply_changes else 'WOULD UPDATE'} "
                    f"| {topic} | roles={merged_roles}"
                )

        self.stdout.write("")
        self.stdout.write(f"Scanned: {scanned}")
        self.stdout.write(f"{'Updated' if apply_changes else 'Would update'}: {changed}")
        self.stdout.write(f"Unchanged: {unchanged}")
        self.stdout.write(f"Missing topic: {missing_topic}")

        if not apply_changes:
            self.stdout.write(
                self.style.WARNING(
                    "Dry run only. No documents were modified. "
                    "Run with --apply after checking the preview."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("Shared role backfill completed.")
            )
