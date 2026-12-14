# Healthcare Backend API

A production-ready RESTful backend for healthcare management built with **Django**, **Django REST Framework (DRF)**, **SimpleJWT**, and **PostgreSQL (Neon)**.

## Features

- **JWT Authentication (`djangorestframework-simplejwt`)**: Custom email-based user model (`accounts.User`), user registration, login, token refresh, and profile endpoint.
- **Patient Management**: Authenticated CRUD APIs strictly scoped so users can only view, update, and delete patients they created.
- **Doctor Management**: Authenticated CRUD APIs for managing doctors, with optional search/specialization filtering and case-insensitive uniqueness validation on email and license number.
- **Patient-Doctor Mappings**: Assign doctors to owned patients, prevent duplicate assignments, inspect all doctors assigned to a patient, and remove assignments safely.
- **Consistent Error Handling & Validation**: Normalized JSON error envelope (`{"error": {"code", "message", "details"}}`) across validation, authentication, authorization, 404, 405, and DB constraint errors.
- **Deployment Ready**: Configured with `dj-database-url`, `python-dotenv`, `whitenoise`, `django-cors-headers`, `gunicorn`, `Procfile`, `build.sh`, and `Dockerfile`.

## Project Structure

```text
Healthcare_Backend/
├── accounts/          # Custom User model & JWT authentication APIs
├── patients/          # Patient model & creator-scoped CRUD APIs
├── doctors/           # Doctor model & shared directory CRUD APIs
├── mappings/          # PatientDoctorMapping model & assignment APIs
├── healthcare/        # Settings, URL routing, exception handler, validators, E2E tests
├── .env.example       # Environment variable template
├── build.sh           # PaaS build script (Render/Railway)
├── Dockerfile         # Container image definition
├── Procfile           # Gunicorn web & release commands
└── requirements.txt
```

## Setup & Local Development

1. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   Copy `.env.example` to `.env` and fill in your values (never commit `.env`):

   ```env
   DJANGO_SECRET_KEY=your-strong-random-secret-key
   DJANGO_DEBUG=True
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
   DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require&channel_binding=require
   NEON_PROJECT_ID=your-neon-project-id
   CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
   JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
   JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
   ```

4. **Apply database migrations and run the server**

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

## API Reference

All protected endpoints require the header:

```http
Authorization: Bearer <access_token>
```

### Health Check
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health/` | Public | Verifies application and PostgreSQL database connectivity |

### 1. Authentication APIs
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register/` | Public | Register user (`name`, `email`, `password`) and return JWT tokens |
| `POST` | `/api/auth/login/` | Public | Log in (`email`, `password`) and return `access` & `refresh` JWT |
| `POST` | `/api/auth/token/refresh/` | Public | Exchange `refresh` token for a new `access` token |
| `GET` | `/api/auth/me/` | JWT | Get the authenticated user's profile |

### 2. Patient Management APIs
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/patients/` | JWT | Create a new patient owned by the authenticated user |
| `GET` | `/api/patients/` | JWT | List all patients created by the authenticated user |
| `GET` | `/api/patients/<id>/` | JWT | Retrieve details of an owned patient |
| `PUT` / `PATCH` | `/api/patients/<id>/` | JWT | Update an owned patient's details |
| `DELETE` | `/api/patients/<id>/` | JWT | Delete an owned patient |

### 3. Doctor Management APIs
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/doctors/` | JWT | Add a new doctor |
| `GET` | `/api/doctors/` | JWT | Retrieve all doctors (supports `?specialization=` and `?search=`) |
| `GET` | `/api/doctors/<id>/` | JWT | Retrieve details of a specific doctor |
| `PUT` / `PATCH` | `/api/doctors/<id>/` | JWT | Update a doctor's details |
| `DELETE` | `/api/doctors/<id>/` | JWT | Delete a doctor record |

### 4. Patient-Doctor Mapping APIs
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/mappings/` | JWT | Assign a doctor to an owned patient (`patient` & `doctor` or `patient_id` & `doctor_id`) |
| `GET` | `/api/mappings/` | JWT | Retrieve all patient-doctor mappings for the user's patients |
| `GET` | `/api/mappings/<patient_id>/` | JWT | Get all doctors assigned to a specific patient |
| `DELETE` | `/api/mappings/<id>/` | JWT | Remove a doctor from a patient by mapping ID |

## API Previews

| 1. API Root (`GET /`) | 2. Register (`/api/auth/register/`) | 3. Token Refresh (`/api/auth/token/refresh/`) | 4. Profile (`GET /api/auth/me/`) |
| :---: | :---: | :---: | :---: |
| ![API Root](docs/screenshots/api-root.jpg) | ![Register Endpoint](docs/screenshots/auth-register.png) | ![Token Refresh Endpoint](docs/screenshots/auth-token-refresh.png) | ![Profile Endpoint](docs/screenshots/auth-profile.png) |
| **Service Directory:** Returns `HTTP 200 OK` with live service health status and clickable URLs for auth, patients, doctors, and mappings endpoints. | **Account Creation:** Accepts `POST` (`name`, `email`, `password`) to register a new user and issue JWT tokens; rejects `GET` requests with structured `405` JSON error details. | **JWT Renewal:** Accepts a `POST` `refresh` token (via raw JSON or HTML form) to mint a new `access` token while blocking unsupported `GET` requests with `405` JSON. | **Auth Protection:** Guards user profile access with `Bearer` JWT authentication, returning `HTTP 401 Unauthorized` and a normalized JSON error when unauthenticated. |

## Running Tests

Run the full automated unit and integration test suite against PostgreSQL:

```bash
python manage.py test -v 2
```

## Production Deployment

1. Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` (your domain), and `DATABASE_URL` in your hosting provider's environment variables.
2. HTTPS redirect is enabled by default in production (`DJANGO_SECURE_SSL_REDIRECT=True`, with `/api/health/` exempt for load balancer healthchecks). Set `DJANGO_SECURE_SSL_REDIRECT=False` if testing locally with `DJANGO_DEBUG=False` over plain HTTP.
3. Deploy using:
   - **Render / Railway / Heroku**: Uses `build.sh` and `Procfile` (`gunicorn healthcare.wsgi:application`).
   - **Docker**: `docker build -t healthcare-backend . && docker run -p 8000:8000 --env-file .env healthcare-backend`.
