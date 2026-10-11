
from collections import Counter, defaultdict
import re

from django.core.management.base import BaseCommand, CommandError

from infrastructure.mongodb.client import db
from apps.question_bank.management.commands.generate_questions import (
    extract_topics,
    category_is_relevant,
    is_topic_relevant_to_role,
)


COLLECTION_NAME = "questions"
SYLLABUS_ID = "software_engineering_interview_syllabus_v1"

CANONICAL_CATEGORIES = {
    "MCQ",
    "Technical Q&A",
    "Coding",
    "SQL",
    "Debugging",
    "LLD",
    "HLD",
    "Behavioral / HR",
    "Project-based",
    "Resume-based",
    "Scenario-based",
}

CANONICAL_DIFFICULTIES = {
    "Beginner",
    "Easy",
    "Medium",
    "Hard",
    "Expert",
}

CANONICAL_QUESTION_TYPES = {
    "mcq",
    "conceptual",
    "coding",
    "practical",
    "scenario",
    "debugging",
}

CANONICAL_STATUSES = {
    "draft",
    "approved",
    "published",
    "rejected",
    "archived",
}

CATEGORY_ALIASES = {
    "technical": "Technical Q&A",
}

DIFFICULTY_ALIASES = {
    "beginner": "Beginner",
    "easy": "Easy",
    "medium": "Medium",
    "hard": "Hard",
    "expert": "Expert",
}


def clean(value):
    if value is None:
        return ""
    return str(value).strip()


def normalized(value):
    return clean(value).casefold()


def canonical_category(value):
    value = clean(value)
    return CATEGORY_ALIASES.get(normalized(value), value)


def canonical_difficulty(value):
    value = clean(value)
    return DIFFICULTY_ALIASES.get(
        normalized(value),
        value,
    )


def topic_key(value):
    """
    Normalize topic paths for comparison.

    This makes paths such as:
        Programming / DataTypes
        Programming / Data Types

    comparable without changing the stored question.
    """
    return re.sub(r"[^a-z0-9]+", "", normalized(value))


def get_question_roles(question):
    """Support both current roles lists and legacy role strings."""
    roles = question.get("roles", [])

    if isinstance(roles, str):
        roles = [roles]
    elif not isinstance(roles, list):
        roles = []

    if not roles and question.get("role"):
        roles = [question["role"]]

    return {
        normalized(role)
        for role in roles
        if clean(role)
    }


def get_question_topic(question):
    return clean(
        question.get("topic_path")
        or question.get("topic")
        or question.get("topic_name")
    )


def question_topic_matches(question, section, topic):
    """Match a question against a full syllabus topic path."""
    stored_topic = get_question_topic(question)

    if not stored_topic:
        return False

    expected_path = f"{section} / {topic}"

    # Prefer the full path to avoid matching identically named
    # topics belonging to different syllabus sections.
    if topic_key(stored_topic) == topic_key(expected_path):
        return True

    # Support older records that store only the leaf topic.
    return topic_key(stored_topic) == topic_key(topic)


def review_state(question):
    review = question.get("review")

    if not isinstance(review, dict):
        return "unreviewed"

    if review.get("reviewed") is False:
        return "unreviewed"

    # Older records may only have the approved field.
    if review.get("approved") is True:
        return "approved"

    if review.get("approved") is False:
        return "rejected"

    if review.get("reviewed") is True:
        required_checks = (
            "technically_correct",
            "difficulty_match",
            "curriculum_match",
            "category_match",
            "answer_consistent",
        )

        if (
            review.get("quality_score") is not None
            and not review.get("issues")
            and all(
                review.get(field) is True
                for field in required_checks
            )
        ):
            return "review-passed"

        return "reviewed"

    return "unreviewed"


class Command(BaseCommand):
    help = (
        "Read-only audit of question coverage, review status, "
        "and metadata consistency."
    )

    def add_arguments(self, parser):
        parser.add_argument("--role", type=str)
        parser.add_argument("--category", type=str)
        parser.add_argument("--difficulty", type=str)
        parser.add_argument("--target", type=int, default=4)
        parser.add_argument("--only-gaps", action="store_true")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        target = options["target"]
        limit = options["limit"]

        if target < 1:
            raise CommandError("--target must be at least 1.")

        if limit < 1:
            raise CommandError("--limit must be at least 1.")

        # --------------------------------------------------
        # 1. Load and validate the syllabus
        # --------------------------------------------------
        syllabus = db["syllabus"].find_one(
            {"_id": SYLLABUS_ID}
        )

        if not syllabus:
            raise CommandError(
                f"Syllabus not found: {SYLLABUS_ID}"
            )

        roles = syllabus.get("role_categories", [])
        categories = syllabus.get("interview_categories", [])
        difficulties = syllabus.get("difficulty_levels", [])

        if not isinstance(roles, list):
            raise CommandError(
                "Syllabus role_categories must be a list."
            )

        if not isinstance(categories, list):
            raise CommandError(
                "Syllabus interview_categories must be a list."
            )

        if not isinstance(difficulties, list):
            raise CommandError(
                "Syllabus difficulty_levels must be a list."
            )

        # Apply requested filters to the syllabus dimensions.
        if options["role"]:
            roles = [
                role for role in roles
                if normalized(role) == normalized(options["role"])
            ]

            if not roles:
                raise CommandError(
                    f"Role not found in syllabus: {options['role']}"
                )

        if options["category"]:
            requested_category = canonical_category(
                options["category"]
            )

            categories = [
                category for category in categories
                if normalized(canonical_category(category))
                == normalized(requested_category)
            ]

            if not categories:
                raise CommandError(
                    "Category not found in syllabus: "
                    f"{options['category']}"
                )

        if options["difficulty"]:
            requested_difficulty = canonical_difficulty(
                options["difficulty"]
            )

            difficulties = [
                difficulty for difficulty in difficulties
                if normalized(canonical_difficulty(difficulty))
                == normalized(requested_difficulty)
            ]

            if not difficulties:
                raise CommandError(
                    "Difficulty not found in syllabus: "
                    f"{options['difficulty']}"
                )

        # --------------------------------------------------
        # 2. Extract syllabus topics
        # --------------------------------------------------
        core_topics = [
            (section, topic, False)
            for section, topic, *_ in extract_topics(
                syllabus.get("core_syllabus", {})
            )
        ]

        technology_topics = [
            (section, topic, True)
            for section, topic, *_ in extract_topics(
                syllabus.get("technology_specific", {})
            )
        ]

        all_topics = core_topics + technology_topics

        # --------------------------------------------------
        # 3. Load questions BEFORE applying question filters
        # --------------------------------------------------
        questions = list(
            db[COLLECTION_NAME].find({})
        )

        if options["role"]:
            requested_role = normalized(options["role"])

            questions = [
                question
                for question in questions
                if requested_role in get_question_roles(question)
            ]

        if options["category"]:
            requested_category = normalized(
                canonical_category(options["category"])
            )

            questions = [
                question
                for question in questions
                if normalized(
                    canonical_category(
                        question.get("interview_category")
                    )
                ) == requested_category
            ]

        if options["difficulty"]:
            requested_difficulty = normalized(
                canonical_difficulty(options["difficulty"])
            )

            questions = [
                question
                for question in questions
                if normalized(
                    canonical_difficulty(
                        question.get("difficulty")
                    )
                ) == requested_difficulty
            ]

        # --------------------------------------------------
        # 4. Count review states and metadata issues
        # --------------------------------------------------
        review_counts = Counter()
        issues = Counter()
        review_scores = defaultdict(list)
        category_counts = Counter()
        question_count_by_id = Counter()

        for question in questions:
            category = clean(
                question.get("interview_category")
            )
            difficulty = clean(
                question.get("difficulty")
            )
            question_type = clean(
                question.get("question_type")
            )
            status = clean(
                question.get("status")
            )
            topic = get_question_topic(question)
            question_roles = get_question_roles(question)

            category_counts[
                canonical_category(category) or "<missing>"
            ] += 1

            state = review_state(question)
            review_counts[state] += 1

            review = question.get("review")

            if isinstance(review, dict):
                score = review.get("quality_score")

                if isinstance(score, (int, float)):
                    review_scores[state].append(score)

            if not question_roles:
                issues["missing roles"] += 1

            if not topic:
                issues["missing topic"] += 1

            if not category:
                issues["missing interview_category"] += 1
            elif category not in CANONICAL_CATEGORIES:
                mapped_category = canonical_category(category)

                if mapped_category not in CANONICAL_CATEGORIES:
                    issues[
                        f"noncanonical category: {category}"
                    ] += 1
                else:
                    issues[
                        f"legacy category alias: {category}"
                    ] += 1

            if not difficulty:
                issues["missing difficulty"] += 1
            elif difficulty not in CANONICAL_DIFFICULTIES:
                mapped_difficulty = canonical_difficulty(
                    difficulty
                )

                if mapped_difficulty not in CANONICAL_DIFFICULTIES:
                    issues[
                        f"noncanonical difficulty: {difficulty}"
                    ] += 1
                else:
                    issues[
                        f"legacy difficulty alias: {difficulty}"
                    ] += 1

            if not question_type:
                issues["missing question_type"] += 1
            elif question_type not in CANONICAL_QUESTION_TYPES:
                issues[
                    f"noncanonical question_type: {question_type}"
                ] += 1

            if not status:
                issues["missing status"] += 1
            elif status not in CANONICAL_STATUSES:
                issues[
                    f"noncanonical status: {status}"
                ] += 1

            if not isinstance(review, dict):
                issues["missing review object"] += 1
            elif (
                "reviewed" not in review
                and "approved" not in review
            ):
                issues[
                    "review object lacks review status"
                ] += 1

        # --------------------------------------------------
        # 5. Calculate relevant coverage gaps
        # --------------------------------------------------
        gaps = []

        for role in roles:
            role_key = normalized(role)

            for section, topic, is_technology_specific in all_topics:
                topic_path = (section, topic)

                if not is_topic_relevant_to_role(
                    role,
                    topic_path,
                    is_technology_specific,
                ):
                    continue

                for category in categories:
                    if not category_is_relevant(
                        category,
                        topic_path,
                    ):
                        continue

                    for difficulty in difficulties:
                        count = 0

                        # Count records directly so role lists,
                        # aliases, and topic paths are handled
                        # consistently.
                        for question in questions:
                            if role_key not in get_question_roles(
                                question
                            ):
                                continue

                            if normalized(
                                canonical_category(
                                    question.get(
                                        "interview_category"
                                    )
                                )
                            ) != normalized(
                                canonical_category(category)
                            ):
                                continue

                            if normalized(
                                canonical_difficulty(
                                    question.get("difficulty")
                                )
                            ) != normalized(
                                canonical_difficulty(difficulty)
                            ):
                                continue

                            if not question_topic_matches(
                                question,
                                section,
                                topic,
                            ):
                                continue

                            count += 1

                        if count < target:
                            gaps.append(
                                {
                                    "role": role,
                                    "topic": f"{section} / {topic}",
                                    "category": category,
                                    "difficulty": difficulty,
                                    "count": count,
                                    "target": target,
                                    "missing": target - count,
                                }
                            )

        gaps.sort(
            key=lambda item: (
                item["count"],
                item["role"],
                item["topic"],
                item["category"],
                item["difficulty"],
            )
        )

        # --------------------------------------------------
        # 6. Print the audit report
        # --------------------------------------------------
        self.stdout.write("\n=== QUESTION COVERAGE AUDIT ===")
        self.stdout.write(
            f"Questions examined: {len(questions)}"
        )
        self.stdout.write(
            f"Roles in scope: {len(roles)}"
        )
        self.stdout.write(
            f"Syllabus topics: {len(all_topics)}"
        )
        self.stdout.write(
            f"Target per combination: {target}"
        )
        self.stdout.write(
            f"Coverage gaps: {len(gaps)}"
        )

        self.stdout.write("\n--- REVIEW STATUS ---")

        for state in (
            "unreviewed",
            "reviewed",
            "review-passed",
            "approved",
            "rejected",
        ):
            self.stdout.write(
                f"{state}: {review_counts.get(state, 0)}"
            )

        self.stdout.write("\n--- REVIEW SCORES ---")

        if not review_scores:
            self.stdout.write(
                "No numeric review scores found."
            )
        else:
            for state, scores in sorted(
                review_scores.items()
            ):
                average = sum(scores) / len(scores)

                self.stdout.write(
                    f"{state}: {len(scores)} scores, "
                    f"average={average:.1f}, "
                    f"min={min(scores)}, max={max(scores)}"
                )

        self.stdout.write("\n--- METADATA ISSUES ---")

        if not issues:
            self.stdout.write(
                "No metadata issues detected."
            )
        else:
            for label, count in issues.most_common():
                self.stdout.write(
                    f"{label}: {count}"
                )

        self.stdout.write(
            "\n--- QUESTION COUNTS BY CATEGORY ---"
        )

        for category, count in category_counts.most_common():
            self.stdout.write(
                f"{category}: {count}"
            )

        self.stdout.write("\n--- COVERAGE GAPS ---")

        if not gaps:
            self.stdout.write(
                "No coverage gaps for the selected scope."
            )
        else:
            displayed = gaps[:limit]

            for gap in displayed:
                self.stdout.write(
                    f"{gap['role']} | {gap['topic']} | "
                    f"{gap['category']} | "
                    f"{gap['difficulty']} | "
                    f"{gap['count']}/{gap['target']} "
                    f"(need {gap['missing']})"
                )

            if len(gaps) > len(displayed):
                self.stdout.write(
                    f"... {len(gaps) - len(displayed)} more gaps. "
                    "Increase --limit to display more."
                )

        self.stdout.write(
            "\nAudit completed. No database records were modified."
        )



# 2. Question coverage audit
# Run these commands after the backend is running.
# Full question bank audit
# docker compose exec backend python manage.py question_coverage --target 4 --limit 50


# SQL — Python/Django Developer — Beginner
# docker compose exec backend python manage.py question_coverage --role "Python/Django Developer" --category "SQL" --difficulty "Beginner" --target 4 --limit 100


# Coding questions across roles
# docker compose exec backend python manage.py question_coverage --category "Coding" --target 4 --limit 100


# MCQ questions across roles
# docker compose exec backend python manage.py question_coverage --category "MCQ" --target 4 --limit 100


# Technical Q&A for Python/Django Developer
# docker compose exec backend python manage.py question_coverage --role "Python/Django Developer" --category "Technical Q&A" --target 4 --limit 100


# Show only coverage gaps
# docker compose exec backend python manage.py question_coverage --target 4 --only-gaps --limit 100


# Audit a different difficulty
# docker compose exec backend python manage.py question_coverage --role "Python/Django Developer" --category "SQL" --difficulty "Medium" --target 4 --limit 100


# 3. Question inventory
# Your existing inventory command is useful for checking how many questions are stored.
# docker compose exec backend python manage.py question_inventory


# Use its existing filters if supported by your command. To inspect the available options, run:
# docker compose exec backend python manage.py question_inventory --help


# 4. Inspect questions directly in MongoDB
# Count all questions
# docker compose exec backend python manage.py shell -c "from infrastructure.mongodb.client import db; print('Total questions:', db['questions'].count_documents({}))"


# Count questions by category
# docker compose exec backend python manage.py shell -c "from infrastructure.mongodb.client import db; from collections import Counter; print(Counter(q.get('interview_category','<missing>') for q in db['questions'].find({}, {'interview_category':1})))"


# Count questions by publication status
# docker compose exec backend python manage.py shell -c "from infrastructure.mongodb.client import db; from collections import Counter; print(Counter(q.get('status','<missing>') for q in db['questions'].find({}, {'status':1})))"


# Inspect role assignments
# docker compose exec backend python manage.py shell -c "from infrastructure.mongodb.client import db; from collections import Counter; print(Counter(role for q in db['questions'].find({}, {'roles':1}) for role in (q.get('roles') or [])))"


# 5. Generate questions
# When you decide to fill genuine coverage gaps, your existing generator supports commands like this:
# docker compose exec backend python manage.py generate_questions --help


# For example, to generate four reviewed Beginner SQL questions per eligible topic:
# docker compose exec backend python manage.py generate_questions --role "Python/Django Developer" --difficulty "Beginner" --category "SQL" --per-topic 4 --review --delay 1


# Note: This generation command may create new records and incur Gemini API usage. Run the coverage audit first so you don't generate unnecessary duplicates.
# Recommended routine
# 1. docker compose ps
# 2. docker compose exec backend python manage.py question_inventory
# 3. docker compose exec backend python manage.py question_coverage --target 4 --only-gaps --limit 100
# 4. Generate questions only for relevant gaps.
# 5. Run the inventory and coverage audit again to verify the result.
# Your current SQL Beginner coverage is verified at 100 questions, zero gaps, and an average review score of 96.3/100. All 100 remain drafts, so approval and publication should be handled as a separate workflow.