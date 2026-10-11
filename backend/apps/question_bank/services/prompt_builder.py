
import json


class PromptBuilder:
    def build_question_prompt(
        self,
        role,
        topic_path,
        difficulty,
        count,
        experience_level=None,
        interview_category="MCQ",
    ):
        topic = " / ".join(topic_path)

        category_instructions = {
            "MCQ": """
Generate multiple-choice questions.
Each question must have exactly four distinct options, A, B, C, D.
Set question_type to "mcq".
Set correct_answer to exactly one option ID.
Provide a detailed answer and explanation.
""",
            "Technical Q&A": """
Generate technical interview questions with detailed model answers.
Test understanding, reasoning, implementation knowledge, and trade-offs.
Do not require MCQ options.
Set question_type to "conceptual" or "practical".
Set options to [] and correct_answer to null.
""",
            "Coding": """
Generate programming problems appropriate for the target role.
Include problem statement, constraints, useful examples, expected output,
solution approach, code where appropriate, and time/space complexity.
Set question_type to "coding" or "practical".
Set options to [] and correct_answer to null.
""",
            "SQL": """
Generate practical SQL interview questions related to the exact syllabus
topic. Ask the candidate to write a query, predict query results, explain
a database operation, or solve a database problem.

Do not use multiple-choice wording such as "Which of the following?"
Do not generate MCQ options.

Set question_type to "practical" or "conceptual".
Set options to [] and correct_answer to null.
Put the expected SQL query or answer in the answer field.
Explain the solution and important reasoning in the explanation field.
Use valid SQL syntax and ensure queries, sample data, and expected results
are mutually consistent. Include schema or sample data when useful.
""",
            "Debugging": """
Generate debugging questions with relevant code, errors, or unexpected
behavior. Explain the root cause and the corrected implementation.
Ensure code and error details are technically consistent.
Set question_type to "debugging" or "practical".
Set options to [] and correct_answer to null.
""",
            "LLD": """
Generate low-level design questions involving classes, interfaces,
relationships, responsibilities, SOLID principles, or design patterns.
Include a reasonable design and explain trade-offs.
Set question_type to "conceptual", "practical", or "scenario".
Set options to [] and correct_answer to null.
""",
            "HLD": """
Generate high-level system design questions involving architecture,
scalability, availability, reliability, data flow, and trade-offs.
Include requirements and constraints where appropriate.
Set question_type to "scenario" or "practical".
Set options to [] and correct_answer to null.
""",
            "Behavioral / HR": """
Generate behavioral or HR interview questions relevant to the role.
Provide a sample response structure and explain what a strong answer
should demonstrate. Never invent the candidate's personal experiences.
Set question_type to "scenario" or "conceptual".
Set options to [] and correct_answer to null.
""",
            "Project-based": """
Generate questions about realistic project implementation decisions,
architecture, challenges, debugging, security, or trade-offs.
Use a clearly labelled hypothetical project scenario when no real project
description has been supplied. Never claim it is the candidate's project.
Set question_type to "scenario" or "practical".
Set options to [] and correct_answer to null.
""",
            "Resume-based": """
Generate questions ONLY from resume text explicitly supplied by the user.
Do not invent candidate experience, projects, qualifications, or skills.
If no resume content is supplied, return no questions and explain that
resume content is required.
Set question_type to "conceptual" or "scenario".
Set options to [] and correct_answer to null.
""",
            "Scenario-based": """
Generate realistic technical scenarios requiring analysis, decisions,
and justification. Include sufficient context and explain the reasoning
behind a strong response.
Set question_type to "scenario" or "practical".
Set options to [] and correct_answer to null.
""",
        }

        if interview_category not in category_instructions:
            raise ValueError(
                f"Unsupported interview category: {interview_category}"
            )

        is_mcq = interview_category == "MCQ"

        schema = {
            "questions": [
                {
                    "question": "Question text",
                    "question_type": "mcq" if is_mcq else "practical",
                    "question_style": "Conceptual",
                    "interview_category": interview_category,
                    "answer": "Detailed correct answer",
                    "correct_answer": "A" if is_mcq else None,
                    "options": (
                        [
                            {"option_id": "A", "text": "Option A"},
                            {"option_id": "B", "text": "Option B"},
                            {"option_id": "C", "text": "Option C"},
                            {"option_id": "D", "text": "Option D"},
                        ]
                        if is_mcq
                        else []
                    ),
                    "explanation": "Detailed reasoning",
                    "key_points": ["Important concept"],
                    "tags": [],
                    "rich_content": {
                        "scenario": None,
                        "code": None,
                        "table_data": None,
                        "formula": None,
                    },
                }
            ]
        }

        return f"""
You are an expert technical interviewer and question author.

Generate exactly {count} high-quality interview questions.

TARGET ROLE:
{role}

EXACT SYLLABUS PATH:
{topic}

DIFFICULTY:
{difficulty}

EXPERIENCE LEVEL:
{experience_level or "Suitable for the specified difficulty"}

REQUIRED INTERVIEW CATEGORY:
{interview_category}

CATEGORY-SPECIFIC INSTRUCTIONS:
{category_instructions[interview_category]}

STRICT RULES:

1. Every question must directly assess the exact syllabus path.
2. Questions must be relevant to the target role.
3. Do not substitute a neighboring topic.
4. Do not repeat the same underlying question or concept.
5. Ensure technical facts, calculations, code, and explanations are correct.
6. Use the exact interview_category "{interview_category}" in every question.
7. The category is not interchangeable with question_type.
8. question_type must be appropriate for the requested category.
9. Only the MCQ category may contain MCQ options.
10. For MCQ, provide exactly four distinct options and one correct option ID.
11. For every non-MCQ category, set options=[] and correct_answer=null.
12. For non-MCQ categories, put the expected answer in the answer field.
13. Include rich_content only when useful.
14. For Resume-based questions, use only supplied resume content.
15. Do not invent candidate-specific experiences.
16. Return valid JSON only, without Markdown fences.

Expected response structure:
{json.dumps(schema, indent=2, ensure_ascii=False)}

Return exactly {count} questions in the questions array.
""".strip()

    def build_review_prompt(
        self,
        role,
        topic_path,
        difficulty,
        question,
        interview_category=None,
    ):
        topic = " / ".join(topic_path)
        category = (
            interview_category
            or question.get("interview_category")
            or "Technical Q&A"
        )

        return f"""
You are an independent senior interviewer reviewing a generated question.

TARGET ROLE: {role}
EXACT SYLLABUS PATH: {topic}
EXPECTED DIFFICULTY: {difficulty}
REQUIRED INTERVIEW CATEGORY: {category}

Review the question and independently verify its technical content.

Assess:
- Technical correctness
- Exact topic relevance
- Role relevance
- Difficulty match
- Interview category match
- Answer and explanation consistency
- MCQ option uniqueness and correct-answer consistency, when applicable
- Code, formula, example, and table consistency
- Clarity and usefulness for interview preparation

CATEGORY FORMAT RULES:
- MCQ must have exactly four valid options and one correct option ID.
- Every non-MCQ category must have options=[] and correct_answer=null.
- SQL questions must be practical or conceptual database questions, not MCQs.
- SQL queries, sample data, expected results, and explanations must agree.
- Reject questions that violate the required category format.

Return JSON only:

{{
  "approved": true,
  "quality_score": 95,
  "technically_correct": true,
  "topic_relevant": true,
  "difficulty_match": true,
  "curriculum_match": true,
  "category_match": true,
  "answer_consistent": true,
  "issues": [],
  "feedback": "Assessment details"
}}

quality_score must be an integer from 0 to 100.
issues must be a list of strings.
Approve only when the content is technically correct and appropriate.
Do not approve a question merely because its generated answer claims to
be correct. Independently check the reasoning and calculations.

QUESTION:
{json.dumps(question, indent=2, ensure_ascii=False)}
""".strip()
