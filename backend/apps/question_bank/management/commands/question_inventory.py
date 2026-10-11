
from django.core.management.base import BaseCommand
from infrastructure.mongodb.client import db


class Command(BaseCommand):
    help = (
        "Report generated question counts by role, topic, "
        "question type, difficulty, category, and status."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--role",
            type=str,
            default=None,
            help="Filter by role, e.g. Python/Django Developer.",
        )
        parser.add_argument(
            "--category",
            type=str,
            default=None,
            help="Filter by interview category, e.g. SQL.",
        )
        parser.add_argument(
            "--difficulty",
            type=str,
            default=None,
            help="Filter by difficulty, e.g. Beginner.",
        )

    def handle(self, *args, **options):
        collection = db["questions"]

        match = {}
        if options["role"]:
            match["roles"] = options["role"]
        if options["category"]:
            match["interview_category"] = options["category"]
        if options["difficulty"]:
            match["difficulty"] = options["difficulty"]

        pipeline = []

        if match:
            pipeline.append({"$match": match})

        pipeline.extend([
            {
                "$group": {
                    "_id": {
                        "role": {
                            "$ifNull": [
                                {"$arrayElemAt": ["$roles", 0]},
                                "Unknown",
                            ]
                        },
                        "topic": {"$ifNull": ["$topic", "Unknown"]},
                        "type": {
                            "$ifNull": ["$question_type", "Unknown"]
                        },
                        "difficulty": {
                            "$ifNull": ["$difficulty", "Unknown"]
                        },
                        "category": {
                            "$ifNull": [
                                "$interview_category",
                                "Unknown",
                            ]
                        },
                        "status": {
                            "$ifNull": ["$status", "Unknown"]
                        },
                    },
                    "count": {"$sum": 1},
                }
            },
            {
                "$sort": {
                    "_id.role": 1,
                    "_id.topic": 1,
                    "_id.category": 1,
                    "_id.difficulty": 1,
                    "_id.type": 1,
                    "_id.status": 1,
                }
            },
        ])

        rows = list(collection.aggregate(pipeline))

        total_questions = sum(row["count"] for row in rows)
        unique_topics = {
            (
                row["_id"]["role"],
                row["_id"]["topic"],
            )
            for row in rows
        }

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("QUESTION INVENTORY REPORT")
        )
        self.stdout.write("=" * 110)
        self.stdout.write(f"Total questions: {total_questions}")
        self.stdout.write(f"Role/topic combinations: {len(unique_topics)}")
        self.stdout.write(f"Grouped rows: {len(rows)}")
        self.stdout.write("=" * 110)

        if not rows:
            self.stdout.write(
                self.style.WARNING("No matching questions found.")
            )
            return

        headers = [
            "ROLE",
            "TOPIC",
            "QUESTION TYPE",
            "DIFFICULTY",
            "CATEGORY",
            "STATUS",
            "COUNT",
        ]

        records = []
        for row in rows:
            item = row["_id"]
            records.append([
                str(item["role"]),
                str(item["topic"]),
                str(item["type"]),
                str(item["difficulty"]),
                str(item["category"]),
                str(item["status"]),
                str(row["count"]),
            ])

        widths = [
            max(len(headers[i]), *(len(r[i]) for r in records))
            for i in range(len(headers))
        ]

        def print_row(values):
            self.stdout.write(
                " | ".join(
                    value.ljust(widths[i])
                    for i, value in enumerate(values)
                )
            )

        print_row(headers)
        self.stdout.write("-+-".join("-" * w for w in widths))

        for record in records:
            print_row(record)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Report complete: {total_questions} questions counted."
            )
        )



# All generated questions = docker compose exec backend python manage.py question_inventory  

# Only SQL questions = docker compose exec backend python manage.py question_inventory --category SQL

# Only Beginner questions = docker compose exec backend python manage.py question_inventory --difficulty Beginner

# One role and difficulty = 
# docker compose exec backend python manage.py question_inventory `
#   --role "Python/Django Developer" `
#   --difficulty Beginner

