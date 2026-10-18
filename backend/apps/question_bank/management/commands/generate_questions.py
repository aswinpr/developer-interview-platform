
import time

from django.core.management.base import BaseCommand, CommandError

from infrastructure.mongodb.client import db
from apps.question_bank.services.question_generator import QuestionGenerator


SYLLABUS_ID = "software_engineering_interview_syllabus_v1"

GENERAL_CATEGORIES = {
    "MCQ",
    "Technical Q&A",
}

PROGRAMMING_ROOTS = {
    "programming",
    "dsa",
    "oop",
    "javascript",
    "react",
    "node.js",
    "python",
    "django",
    "django rest framework",
    "java",
    "spring boot",
}

DATABASE_ROOTS = {
    "dbms / sql",
    "nosql",
}

DEBUGGING_ROOTS = PROGRAMMING_ROOTS | DATABASE_ROOTS | {
    "web development",
    "apis",
    "testing",
    "cloud / devops",
    "security",
}

PROJECT_ROOTS = DEBUGGING_ROOTS | {
    "operating systems",
    "computer networks",
    "system design",
    "git",
}

SCENARIO_ROOTS = PROJECT_ROOTS

METADATA_KEYS = {
    "description",
    "version",
    "id",
    "code",
    "order",
    "count",
    "duration",
    "marks",
    "weight",
    "url",
}

LABEL_KEYS = {
    "name",
    "title",
    "topic",
    "subject",
    "group",
    "technology",
    "category",
    "label",
}

CHILD_KEYS = {
    "topics",
    "subtopics",
    "subjects",
    "chapters",
    "sections",
    "concepts",
    "subsections",
    "units",
    "modules",
    "items",
}


# Technology-specific syllabus roots allowed for each role.
# Core syllabus topics remain available to every role.
ROLE_TECHNOLOGY_MAP = {
    "python/django developer": {
        "python",
        "django",
        "django rest framework",
    },
    "react developer": {
        "javascript",
        "react",
    },
    "java/spring boot developer": {
        "java",
        "spring boot",
    },
    "node.js developer": {
        "javascript",
        "node.js",
    },
    "frontend developer": {
        "javascript",
        "react",
    },
    "backend developer": {
        "python",
        "django",
        "django rest framework",
        "node.js",
        "java",
        "spring boot",
    },
    "full stack developer": {
        "javascript",
        "react",
        "node.js",
        "python",
        "django",
        "django rest framework",
        "java",
        "spring boot",
    },
    "software developer": {
        "python",
        "django",
        "django rest framework",
        "javascript",
        "react",
        "node.js",
        "java",
        "spring boot",
    },
    "software engineer": {
        "python",
        "django",
        "django rest framework",
        "javascript",
        "react",
        "node.js",
        "java",
        "spring boot",
    }, 
}

TECHNOLOGY_AREA_ROOTS = {
    "sql/dbms": {"dbms / sql", "nosql"},
    "python": {"python"},
    "django": {"django", "django rest framework"},
    "javascript/react": {"javascript", "react"},
    "git/docker/deployment": {"git", "cloud / devops"},
}



def normalize_text(value):
    return " ".join(str(value).split())


def get_node_label(node):
    if not isinstance(node, dict):
        return None

    for key in (
        "name",
        "title",
        "topic",
        "subject",
        "group",
        "technology",
        "category",
        "label",
    ):
        value = node.get(key)

        if isinstance(value, str) and value.strip():
            return normalize_text(value)

    return None


def extract_topics(section):
    """
    Extract syllabus topics while preserving their hierarchical paths.

    Examples:
        Programming / Variables
        DBMS / SQL / Joins
        System Design / HLD / Caching
        Python / Data Types
    """
    results = {}

    def walk(node, path=()):
        if isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    value = normalize_text(item)

                    if value:
                        topic_path = path + (value,)
                        results[" / ".join(topic_path)] = topic_path

                elif isinstance(item, (dict, list)):
                    walk(item, path)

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
                walk(value, current_path)
            else:
                walk(value, current_path + (normalize_text(key),))

        if label and not has_children and current_path:
            results[" / ".join(current_path)] = current_path

    walk(section)
    return list(results.values())


def canonical_value(value, allowed_values):
    if not isinstance(value, str):
        return None

    lookup = {
        item.casefold(): item
        for item in allowed_values
        if isinstance(item, str)
    }

    return lookup.get(value.strip().casefold())


def category_is_relevant(category, topic_path):
    """
    Decide whether an interview category fits the syllabus topic.

    SQL, LLD and HLD use strict hierarchical matching to prevent
    unrelated topics from being selected.
    """
    if not topic_path:
        return False

    normalized_path = [
        str(part).strip().casefold()
        for part in topic_path
    ]

    root = normalized_path[0]
    path_length = len(normalized_path)

    if category in GENERAL_CATEGORIES:
        return True

    # Resume-based questions require actual resume content.
    if category == "Resume-based":
        return False

    # Do not generate HR questions from arbitrary technical topics.
    if category == "Behavioral / HR":
        return any(
            part in {
                "behavioral / hr",
                "behavioral",
                "human resources",
            }
            for part in normalized_path
        )

    # SQL is restricted to the relational DBMS / SQL syllabus.
    if category == "SQL":
        return root == "dbms / sql"

    # LLD is restricted to OOP or the dedicated LLD branch.
    # Exact path matching prevents "Loops" from matching "oop".
    if category == "LLD":
        return (
            root == "oop"
            or (
                root == "system design"
                and path_length >= 2
                and normalized_path[1] == "lld"
            )
        )

    # HLD is restricted to the dedicated HLD branch.
    if category == "HLD":
        return (
            root == "system design"
            and path_length >= 2
            and normalized_path[1] == "hld"
        )

    if category == "Coding":
        return root in PROGRAMMING_ROOTS

    if category == "Debugging":
        return root in DEBUGGING_ROOTS

    if category == "Project-based":
        return root in PROJECT_ROOTS

    if category == "Scenario-based":
        return root in SCENARIO_ROOTS

    return False


def is_topic_relevant_to_role(role, topic_path, is_technology_specific):
    """
    Keep core syllabus topics available for every role, but restrict
    technology-specific topics to the selected role's technology map.
    """
    if not topic_path:
        return False

    if not is_technology_specific:
        return True

    role_key = role.strip().casefold()
    root = str(topic_path[0]).strip().casefold()

    allowed_technologies = ROLE_TECHNOLOGY_MAP.get(role_key)

    # Fail closed for an unconfigured role: do not assign unrelated
    # technology-specific topics automatically.
    if allowed_technologies is None:
        return False

    return root in allowed_technologies


def get_generation_categories(requested_category, syllabus_categories):
    if requested_category.casefold() != "all":
        category = canonical_value(
            requested_category,
            syllabus_categories,
        )

        if category is None:
            raise CommandError(
                "Invalid category. Available categories: "
                + ", ".join(syllabus_categories)
            )

        if category == "Resume-based":
            raise CommandError(
                "Resume-based generation requires actual resume content. "
                "Resume input is not integrated yet, so this category "
                "cannot be generated safely."
            )

        return [category]

    # Do not invent candidate-specific resume details.
    return [
        category
        for category in syllabus_categories
        if category != "Resume-based"
    ]


class Command(BaseCommand):
    help = (
        "Generate interview questions from the MongoDB master syllabus "
        "using Gemini."
    )

    def add_arguments(self, parser):
        parser.add_argument("--role", default=None)

        parser.add_argument(
            "--subject",
            default=None,
            help="Restrict generation to a top-level syllabus subject, e.g. DSA, OOP, Git, or Python.",
        )

        
        parser.add_argument(
            "--technology-area",
            default="all",
            choices=[
                "all",
                "sql/dbms",
                "python",
                "django",
                "javascript/react",
                "git/docker/deployment",
            ],
            help="Restrict generation to a technology area or use 'all'.",
        )


        parser.add_argument(
            "--difficulty",
            default="Beginner",
            help="Difficulty from the master syllabus.",
        )

        parser.add_argument(
            "--category",
            default="MCQ",
            help='One syllabus category or "all". Defaults to MCQ.',
        )

        parser.add_argument(
            "--experience-level",
            default=None,
            help="Optional experience level from the master syllabus.",
        )

        parser.add_argument("--per-topic", type=int, default=3)
        parser.add_argument("--limit-topics", type=int, default=0)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--review", action="store_true")
        parser.add_argument("--delay", type=float, default=1.0)

    def handle(self, *args, **options):
        if not 1 <= options["per_topic"] <= 20:
            raise CommandError("--per-topic must be between 1 and 20.")

        if options["limit_topics"] < 0:
            raise CommandError("--limit-topics cannot be negative.")

        if options["delay"] < 0:
            raise CommandError("--delay cannot be negative.")

        syllabus = db["syllabus"].find_one({
            "_id": SYLLABUS_ID,
        })

        if not syllabus:
            raise CommandError(
                "Master syllabus not found in MongoDB."
            )

        allowed_difficulties = syllabus.get("difficulty_levels", [])
        allowed_categories = syllabus.get("interview_categories", [])
        allowed_experience_levels = syllabus.get("experience_levels", [])

        if not allowed_difficulties or not allowed_categories:
            raise CommandError(
                "The master syllabus must define difficulty_levels "
                "and interview_categories."
            )

        difficulty = canonical_value(
            options["difficulty"],
            allowed_difficulties,
        )

        if difficulty is None:
            raise CommandError(
                "Invalid difficulty. Available values: "
                + ", ".join(allowed_difficulties)
            )

        experience_level = None

        if options["experience_level"]:
            experience_level = canonical_value(
                options["experience_level"],
                allowed_experience_levels,
            )

            if experience_level is None:
                raise CommandError(
                    "Invalid experience level. Available values: "
                    + ", ".join(allowed_experience_levels)
                )

        roles = [
            role
            for role in syllabus.get("role_categories", [])
            if isinstance(role, str) and role.strip()
        ]

        if options["role"]:
            requested_role = options["role"].strip().casefold()
            roles = [
                role
                for role in roles
                if role.casefold() == requested_role
            ]

            if not roles:
                raise CommandError(
                    "Role not found in the master syllabus."
                )

        try:
            categories = get_generation_categories(
                options["category"].strip(),
                allowed_categories,
            )
        except (AttributeError, TypeError) as exc:
            raise CommandError(
                "Invalid --category value."
            ) from exc

        # Extract core and technology-specific topics separately.
        core_topics = extract_topics(
            syllabus.get("core_syllabus", {})
        )

        technology_topics = extract_topics(
            syllabus.get("technology_specific", {})
        )

        if not core_topics and not technology_topics:
            raise CommandError(
                "No topics found in the master syllabus."
            )

        targets = []

        for role in roles:
            role_topics = []

            for topic_path in core_topics:
                if topic_path not in role_topics:
                    role_topics.append(topic_path)

            for topic_path in technology_topics:
                if is_topic_relevant_to_role(
                    role,
                    topic_path,
                    is_technology_specific=True,
                ):
                    if topic_path not in role_topics:
                        role_topics.append(topic_path)

            
            technology_area = options["technology_area"]

            if technology_area != "all":
                allowed_roots = TECHNOLOGY_AREA_ROOTS[technology_area]
                role_topics = [
                    topic_path
                    for topic_path in role_topics
                    if topic_path
                    and topic_path[0].strip().casefold() in allowed_roots
                ]

            subject = options.get("subject")

            if subject:
                subject_key = subject.strip().casefold()
                role_topics = [
                    topic_path
                    for topic_path in role_topics
                    if topic_path
                    and topic_path[0].strip().casefold() == subject_key
                ]

            for topic_path in role_topics:
                for category in categories:
                    if category_is_relevant(category, topic_path):
                        targets.append(
                            (role, topic_path, category)
                        )

            # Limit eligible targets only after category filtering.
            if options["limit_topics"]:
                role_target_indices = [
                    index
                    for index, target in enumerate(targets)
                    if target[0] == role
                ]

                allowed_indices = set(
                    role_target_indices[:options["limit_topics"]]
                )

                targets = [
                    target
                    for index, target in enumerate(targets)
                    if target[0] != role or index in allowed_indices
                ]


        unique_topics = {
            " / ".join(topic_path)
            for _, topic_path, _ in targets
        }

        self.stdout.write(
            f"Roles: {len(roles)} | "
            f"Topics: {len(unique_topics)} | "
            f"Categories requested: {len(categories)} | "
            f"Eligible targets: {len(targets)} | "
            f"Difficulty: {difficulty}"
        )

        if options["dry_run"]:
            for index, (role, topic_path, category) in enumerate(
                targets,
                start=1,
            ):
                self.stdout.write(
                    f"{index}. {role} | "
                    f"{' / '.join(topic_path)} | {category}"
                )

            self.stdout.write(
                "Dry run only; no Gemini API calls or question writes."
            )
            return

        generator = QuestionGenerator()

        totals = {
            "saved": 0,
            "duplicates": 0,
            "rejected": 0,
            "failed_targets": 0,
            "skipped": 0,
        }

        for index, (role, topic_path, category) in enumerate(
            targets,
            start=1,
        ):
            topic = " / ".join(topic_path)

            existing_count = db["questions"].count_documents({
                "topic": topic,
                "difficulty": difficulty,
                "interview_category": category,
                "status": {"$ne": "rejected"},
            })

            needed = max(
                0,
                options["per_topic"] - existing_count,
            )

            if needed == 0:
                totals["skipped"] += 1
                self.stdout.write(
                    f"[{index}/{len(targets)}] SKIP | "
                    f"{role} | {topic} | {category} "
                    f"({existing_count} already exist)"
                )
                continue

            try:
                result = generator.generate_topic(
                    role=role,
                    topic_path=topic_path,
                    difficulty=difficulty,
                    count=needed,
                    review=options["review"],
                    interview_category=category,
                    experience_level=experience_level,
                )

                for key in ("saved", "duplicates", "rejected"):
                    totals[key] += result.get(key, 0)

                self.stdout.write(
                    f"[{index}/{len(targets)}] "
                    f"{role} | {topic} | {category}: "
                    f"saved {result.get('saved', 0)}, "
                    f"duplicates {result.get('duplicates', 0)}, "
                    f"rejected {result.get('rejected', 0)}"
                )

                for error in result.get("errors", []):
                    self.stderr.write(
                        self.style.WARNING(
                            f"  Question issue: {error}"
                        )
                    )

            except Exception as exc:
                totals["failed_targets"] += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"Failed: {role} | {topic} | "
                        f"{category}: {exc}"
                    )
                )

            if index < len(targets):
                time.sleep(options["delay"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Finished. Saved: {totals['saved']}; "
                f"duplicates: {totals['duplicates']}; "
                f"rejected: {totals['rejected']}; "
                f"failed targets: {totals['failed_targets']}; "
                f"skipped: {totals['skipped']}."
            )
        )
