# Developer Interview Platform

Standalone software developer interview practice platform. It has no dependency on the CMA application.

## Stack
- React + Vite frontend
- Django REST Framework backend
- MongoDB through PyMongo
- JWT-based authentication
- Isolated code runner planned for a later phase

## Architecture

```mermaid
flowchart LR
    person[User] --> browser

    subgraph compose[Docker Compose]
        subgraph frontend[Frontend container :5173]
            browser[Browser UI<br/>React + Vite]
            routes[Pages and routes<br/>Home · Login · Register<br/>Dashboard · Practice]
            auth[AuthContext<br/>sessionStorage JWT]
            client[Axios API client<br/>JSON requests]
            browser --> routes
            routes --> auth
            routes --> client
            auth --> client
        end

        subgraph backend[Backend container :8000]
            api[Django REST Framework API]
            authapi[Auth endpoints<br/>/api/auth/]
            syllabusapi[Syllabus endpoints<br/>/api/syllabus/]
            questionapi[Question endpoints<br/>/api/questions/]
            health[Health endpoint<br/>/api/health/]
            mongoaccess[PyMongo data access]
            api --> authapi
            api --> syllabusapi
            api --> questionapi
            api --> health
            authapi --> mongoaccess
            syllabusapi --> mongoaccess
            questionapi --> mongoaccess
            health --> mongoaccess
        end

        db[(MongoDB :27017<br/>users · syllabus · questions)]
        volume[(Persistent Docker volume<br/>interview_mongodb_data)]
        db --- volume
        mongoaccess --> db
    end

    client <-->|HTTP JSON API<br/>localhost:8000/api| api

    subgraph maintenance[Seed and maintenance workflows]
        syllabusjson[backend/data/<br/>software_engineering_interview_syllabus.json]
        questionsjson[backend/data/<br/>question_bank_seed.json]
        imports[Django management commands<br/>import_syllabus · import_questions]
        generator[Question generation command<br/>Gemini client · prompt builder · validator]
        gemini[Google Gemini API]
        syllabusjson --> imports
        questionsjson --> imports
        imports --> mongoaccess
        generator --> gemini
        gemini --> generator
        generator --> mongoaccess
    end

    subgraph planned[Planned, not currently deployed]
        runner[Isolated code runner]
        features[Interview · job analysis<br/>practice sessions · progress tracking]
    end

    classDef plannedStyle stroke-dasharray: 5 5,color:#666;
    class runner,features plannedStyle;
```

The frontend currently reads the syllabus and published question bank and supports registration/login. Seed imports and Gemini question generation are explicit backend management workflows; Gemini is not called by the user-facing API. The code runner and the additional feature modules are planned and are not included in the Compose services.

## Start
1. Copy `.env.example` to `.env` and replace `DJANGO_SECRET_KEY`.
2. Run `docker compose up --build`.
3. Open http://localhost:5173 and API health at http://localhost:8000/api/health/.

The current implementation includes the starter UI, authentication, syllabus and question APIs, and a MongoDB health endpoint. Progress tracking and other interview features remain future work.
