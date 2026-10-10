# Developer Interview Platform

Standalone software developer interview practice platform. It has no dependency on the CMA application.

## Stack
- React + Vite frontend
- Django REST Framework backend
- MongoDB through PyMongo
- Independent authentication to be implemented next
- Isolated code runner planned for a later phase

## Start
1. Copy `.env.example` to `.env` and replace `DJANGO_SECRET_KEY`.
2. Run `docker compose up --build`.
3. Open http://localhost:5173 and API health at http://localhost:8000/api/health/.

This foundation includes a starter UI and MongoDB health endpoint. Authentication, syllabus APIs, question bank, and progress tracking are the next implementation steps.
