# Medication Reminders

A reminder application by **Erasong Technologies** for people who take medicine. A person writes down what they were told to take, at what times of day, and for how long. After that, the system reminds them at each dose time until the course ends.

A course is one medicine taken on a set pattern, for example "one tablet at 08:00 and 20:00 for seven days".

## What finished looks like

Anyone can open the app and:

- create an account and confirm their email address
- set a course of medicine with a first day, and a last day or none
- see every dose listed at the hour they will take it, including on the days the clocks change
- get a reminder at that hour, with nobody pressing anything
- say whether they took the dose

Finished means it is live on the internet, not just on a laptop. Someone in another country can use it reliably on their own local clock.

## The road map

Seven sprints, each building on the one before:

| # | Sprint | What it delivers |
|---|---|---|
| 1 | Somebody to remind | People create an account, come back to it, and say where they live |
| 2 | A course with an end | People record a medicine, an amount, the times of day, a first day and a last day or none |
| 3 | The hour on their own clock | Every dose is listed at the local hour, including on the days the clocks change |
| 4 | A reminder you can answer | The app sends a reminder, and the person's answer becomes the record |
| 5 | Work nobody starts | Reminders go out on their own, at each person's local hour, in many countries, never twice |
| 6 | An address that is theirs | Nothing is sent until the person proves the email address is theirs |
| 7 | Somewhere with its own clock | The app is live on the internet, and the server's own clock and time zone never leak into what people see |

## The hard part

"08:00" is not a time until you say where. In places that use daylight saving time, the clocks move forward one hour in spring and back one hour in autumn. So one day a year has 23 hours, and one has 25.

Sprint 3 solves this. Suppose an app stores each dose as a fixed moment, such as "07:00 in UTC". UTC is the world's reference time. In London in summer, 07:00 UTC is 08:00 on the wall clock. After the clocks go back in October, the same stored moment shows as 07:00. The dose is now an hour early, and nobody notices until it happens.

You can check sprint 3 in ten seconds, without waiting for the clocks to change. Set a course that runs across the day the clocks change where you live. Open the plan and check that every dose still says 08:00.

## What the app does not do

It does not give medical advice. It repeats what the person wrote down. It does not check drug interactions, work out doses, or say what to do about a missed dose.

## Architecture & stack

- **Django** with **Django REST Framework** for the API.
- **SimpleJWT** with httpOnly cookie sessions and database token blacklisting against a custom user model in `apps/users`.
- **drf-spectacular** for the OpenAPI schema, served at `/api/schema/` and browsable at `/api/docs/`.
- **React** with **Vite** and **TypeScript** for the web client.
- **Chakra UI** for accessible components, and **React Router** for routing.
- **TanStack Query** for API state management and caching.

## Local setup

Copy `backend/.env.example` to `backend/.env` before the first run.

### Backend (`http://localhost:8000`)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

### Frontend (`http://localhost:5173`)

```bash
cd frontend
npm install
npm run dev
```

## Project structure

```text
backend/
├── config/
│   ├── settings/        # base, development, production, test
│   └── urls.py          # root URL routing
├── apps/
│   ├── users/           # custom user model, sessions, and auth
│   └── courses/         # medication courses and schedule patterns
├── utils/               # shared base models and middleware
├── manage.py
└── requirements.txt

frontend/
└── src/
    ├── api/
    │   ├── generated/   # generated from the OpenAPI schema
    │   └── hooks/       # TanStack Query hooks
    ├── pages/           # top-level route screens
    ├── features/        # auth, courses, and domain modules
    ├── router/          # routes, guards, and layouts
    ├── shared/          # reusable UI components and utilities
    └── theme/           # design tokens and theme configuration
```

## Common commands

| Command | What it does |
| --- | --- |
| `cd backend && pytest` | Run the backend test suite. |
| `cd backend && python manage.py spectacular --file ../frontend/_schema.yml` | Export the OpenAPI schema from Django. |
| `cd frontend && npx openapi-ts --input _schema.yml --output src/api/generated` | Regenerate the typed frontend API client from the schema. |
| `cd frontend && npm run test` | Run the frontend unit and component test suite. |
| `cd frontend && npm run build` | Type-check and build the production frontend bundle. |

---

© Erasong Technologies. All rights reserved.
