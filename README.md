# Recipe Box API

A RESTful recipe management API refactored from a monolithic Flask application into a three-service architecture. The project demonstrates microservice separation, JWT authentication, service-to-service communication, database isolation, and resource-level authorization.

## Architecture

The application consists of three independent Flask services:

| Service | Responsibility | Port |
|---|---|---:|
| Gateway | Request routing and inter-service communication | 5000 |
| Users | Registration, login, and JWT issuance | 5001 |
| Recipes | Recipe management, tags, and authorization | 5002 |

Each database-backed service owns its own SQLite database. The Gateway does not maintain persistent application data.

### Authentication and Request Flow

**Login flow:**
1. The client sends credentials to the Gateway at `POST /auth/login`.
2. The Gateway forwards the credentials to the Users service.
3. Users validates the credentials and issues a signed JWT.
4. The Gateway returns the authentication response to the client.

**My-recipes flow:**
1. The client sends `GET /auth/me/recipes` to the Gateway with a Bearer JWT.
2. The Gateway checks for the Authorization header and adds the internal service token.
3. The Gateway forwards both headers to the Recipes service.
4. Recipes validates the internal service token and JWT, identifies the authenticated user, and retrieves that user's recipes.
5. The Gateway returns the recipe data and a downstream service status.

The internal service token is transmitted through the `X-Internal-Token` header. JWT authentication identifies the user, while the internal token verifies service-to-service communication.

The Gateway returns HTTP 200 for downstream errors or unavailable service responses, with `recipes_status` indicating the downstream condition.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Flask | REST API framework |
| Flask-SQLAlchemy | Database integration |
| Flask-Migrate / Alembic | Database migrations |
| SQLite | Relational databases |
| PyJWT | JWT authentication |
| Werkzeug | Password hashing |
| python-dotenv | Environment configuration |
| HTTPX | Inter-service HTTP communication |
| Flask-Caching | Recipe response caching |
| Flask-Limiter | Request rate limiting |
| pytest | Automated testing |

## Project Structure

```text
recipe-box-api/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   └── routes/
│       └── gateway_routes.py
│
├── users_service/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes.py
│   └── migrations/
│
├── recipes_service/
│   ├── app.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes.py
│   ├── serializers.py
│   ├── services.py
│   └── migrations/
│
├── tests/
│   ├── gateway/
│   ├── users/
│   └── recipes/
│
├── migrations/          # Historical monolith migrations
├── wsgi.py              # Gateway entry point
├── requirements.txt
├── .env.example
├── REFACTOR_PLAN.md
├── Security_notes.md
└── README.md
```

The root `migrations/` directory preserves the original monolithic application's migration history. The Users and Recipes services each maintain their own independent migration directories.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/heintzmason2-sys/recipe-box-api-mason.git
cd recipe-box-api-mason
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file:

```bash
cp .env.example .env
```

Configure both required secrets:

```env
JWT_SECRET=your-long-random-secret
INTERNAL_SERVICE_TOKEN=your-long-random-internal-token
```

Generate secure random values using Python:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48)); print(secrets.token_urlsafe(48))"
```

Use separate generated values for each variable.

Never commit `.env` or expose these secrets.

## Database Migrations

Each database-backed service maintains its own migration history.

Initialize the Users database:

```bash
flask --app 'users_service:create_app' db upgrade
```

Initialize the Recipes database:

```bash
flask --app 'recipes_service.app:create_app' db upgrade
```

The Gateway does not require database initialization.

## Running the Services

Start each service in a separate terminal with the virtual environment activated.

**Terminal 1 — Users service:**

```bash
flask --app 'users_service:create_app' run --host 127.0.0.1 --port 5001
```

**Terminal 2 — Recipes service:**

```bash
flask --app 'recipes_service.app:create_app' run --host 127.0.0.1 --port 5002
```

**Terminal 3 — Gateway:**

```bash
flask --app 'wsgi:app' run --host 127.0.0.1 --port 5000
```

The Gateway is available at:

```text
http://127.0.0.1:5000
```

## API Endpoint Reference

### Gateway — Port 5000

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | Proxies login requests to Users |
| GET | `/auth/me/recipes` | Proxies authenticated recipe requests to Recipes |

### Users — Port 5001

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Registers a new user |
| POST | `/auth/login` | Authenticates a user and issues a JWT |

New accounts receive the default `user` role. Passwords must contain at least 12 characters.

### Recipes — Port 5002

| Method | Endpoint | Authentication |
|---|---|---|
| GET | `/recipes` | Public |
| GET | `/recipes/<recipe_id>` | Optional JWT |
| GET | `/my-recipes` | Required JWT |
| POST | `/recipes` | Required JWT |
| PATCH | `/recipes/<recipe_id>` | Required JWT |
| PUT | `/recipes/<recipe_id>/tags` | Required JWT |
| DELETE | `/recipes/<recipe_id>` | Required JWT |

The public recipe listing returns public recipes only. Individual recipe access respects public visibility and ownership permissions.

Recipe creation assigns ownership using the authenticated user's identity. Recipe owners and administrators can manage recipes according to the authorization rules.

## Security

Security features include:

- Password hashing using Werkzeug.
- HS256-signed JWT authentication.
- One-hour JWT expiration.
- Role-based authorization.
- Recipe ownership enforcement.
- Separate internal service token validation.
- Environment-based secret configuration.
- Registration and login rate limiting.
- Parameterized database operations.
- Independent service databases.

## Automated Testing

The project uses pytest to test the Gateway, Users service, and Recipes service.

Run the complete test suite:

```bash
pytest -q
```

The current test suite contains **27 automated tests**.

A fresh-clone verification was completed using a new virtual environment, freshly installed dependencies, and locally configured environment variables.

Result:

```text
27 passed
```

## Deliberately Excluded Functionality

The refactored architecture intentionally excludes several features from the original monolithic application:

- The original root welcome endpoint (`GET /`).
- The original asynchronous demonstration endpoint (`/recipes/async-demo`).
- The nutrition label endpoint (`/nutrition_label`).

The Gateway currently proxies only login and authenticated my-recipes requests. Registration and the remaining recipe operations are handled directly by their respective services.

## Project Goal

This project demonstrates the transition from a monolithic Flask application to a service-oriented backend architecture, with an emphasis on authentication, service boundaries, independent database ownership, API security, and maintainable backend design.