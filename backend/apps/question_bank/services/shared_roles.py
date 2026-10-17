
ALL_ROLES = [
    "Software Developer",
    "Software Engineer",
    "Full Stack Developer",
    "Frontend Developer",
    "Backend Developer",
    "Python/Django Developer",
    "React Developer",
    "Java/Spring Boot Developer",
    "Node.js Developer",
]

# Shared roles for technology-specific topics.
TECHNOLOGY_ROLE_MAP = {
    "python": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
    ],
    "django": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
    ],
    "django rest framework": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
    ],
    "javascript": [
        "Software Developer", "Software Engineer", "Full Stack Developer",
        "Frontend Developer", "Backend Developer", "React Developer",
        "Node.js Developer",
    ],
    "react": [
        "Software Developer", "Software Engineer", "Full Stack Developer",
        "Frontend Developer", "React Developer",
    ],
    "node.js": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Node.js Developer",
    ],
    "java": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Java/Spring Boot Developer",
    ],
    "spring boot": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Java/Spring Boot Developer",
    ],
}

# Explicit mappings for core subjects.
CORE_ROLE_MAP = {
    "programming": ALL_ROLES,
    "data structures and algorithms": ALL_ROLES,
    "dsa": ALL_ROLES,
    "object-oriented programming": ALL_ROLES,
    "oop": ALL_ROLES,
    "dbms": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
        "Java/Spring Boot Developer", "Node.js Developer",
    ],
    "nosql": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
        "Java/Spring Boot Developer", "Node.js Developer",
    ],
    "operating systems": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer",
    ],
    "computer networks": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Frontend Developer",
    ],
    "git": ALL_ROLES,
    "web development": [
        "Software Developer", "Software Engineer", "Full Stack Developer",
        "Frontend Developer", "Backend Developer", "React Developer",
        "Node.js Developer",
    ],
    "apis": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Python/Django Developer",
        "Java/Spring Boot Developer", "Node.js Developer",
    ],
    "system design": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer", "Java/Spring Boot Developer",
        "Python/Django Developer", "Node.js Developer",
    ],
    "testing": [
        "Software Developer", "Software Engineer", "Full Stack Developer",
        "Frontend Developer", "Backend Developer",
    ],
    "cloud/devops": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer",
    ],
    "security": [
        "Software Developer", "Software Engineer", "Backend Developer",
        "Full Stack Developer",
    ],
}

def get_shared_roles(topic):
    """Return applicable roles based on a topic's syllabus root."""
    if not isinstance(topic, str) or not topic.strip():
        return []

    parts = [part.strip().casefold() for part in topic.split(" / ")]
    root = parts[0]

    if root in TECHNOLOGY_ROLE_MAP:
        return TECHNOLOGY_ROLE_MAP[root].copy()

    if root in CORE_ROLE_MAP:
        return list(CORE_ROLE_MAP[root])

    # Unknown subjects should not be assigned to every role automatically.
    return []
