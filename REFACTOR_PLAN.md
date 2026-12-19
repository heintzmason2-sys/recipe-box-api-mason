# Recipe Box API — Microservices Refactor

## 1. Refactoring Overview

The original Recipe Box API was a monolithic Flask application responsible for authentication, recipe management, database persistence, and authorization.

The application has been refactored into three independent Flask services:

1. Gateway — request routing and inter-service communication.
2. Users Service — account registration, authentication, and JWT issuance.
3. Recipes Service — recipe management, ownership, and authorization.

The objective was to establish clear service boundaries, independent database ownership, and secure communication while preserving the original application's essential functionality.

## 2. Final Architecture

### Gateway

Location: `app/`

Entry point: `wsgi.py`

Port: `5000`

Responsibilities:
- Coordinates communication between backend services.
- Proxies login requests to the Users service.
- Proxies authenticated my-recipes requests to the Recipes service.
- Adds the internal service token to downstream requests.
- Handles downstream errors and unavailable service responses.

Gateway endpoints:
- `POST /auth/login`
- `GET /auth/me/recipes`

The Gateway does not own a database.

### Users Service

Location: `users_service/`

Port: `5001`

Responsibilities:
- User registration.
- Credential validation.
- Secure password hashing using Werkzeug.
- JWT creation and signing.
- User account persistence.

Database: `users.db`

Migration directory: `users_service/migrations/`

Endpoints:
- `POST /auth/register`
- `POST /auth/login`

JWT configuration:
- HS256 signing algorithm.
- One-hour expiration.
- User identity and role included in the token.

### Recipes Service

Location: `recipes_service/`

Port: `5002`

Responsibilities:
- Recipe creation and retrieval.
- Recipe updates and deletion.
- Recipe ownership enforcement.
- Public and private recipe visibility.
- Recipe tag management.
- JWT and internal service token validation.
- Recipe response serialization.

Database: `recipes_fresh.db`

Migration directory: `recipes_service/migrations/`

Endpoints:
- `GET /recipes`
- `GET /recipes/<recipe_id>`
- `GET /my-recipes`
- `POST /recipes`
- `PATCH /recipes/<recipe_id>`
- `PUT /recipes/<recipe_id>/tags`
- `DELETE /recipes/<recipe_id>`

## 3. Service Communication and Authentication

### Login Flow

1. The client submits credentials to Gateway `POST /auth/login`.
2. The Gateway forwards the request to Users.
3. Users validates the credentials against its own database.
4. Users generates a signed JWT containing the user's identity and role.
5. The Gateway returns the authentication response to the client.

### My-Recipes Flow

1. The client sends `GET /auth/me/recipes` with a Bearer JWT.
2. The Gateway checks for the Authorization header.
3. The Gateway adds the `X-Internal-Token` header.
4. The Gateway forwards both headers to Recipes.
5. Recipes validates the internal service token and JWT.
6. Recipes identifies the authenticated user and retrieves that user's recipes.
7. The Gateway returns the response and downstream service status.

### Security Boundaries

- JWT authentication establishes the identity and role of the user.
- The internal service token verifies trusted service-to-service communication.
- Users and Recipes maintain separate databases.
- Recipe ownership is enforced within the Recipes service.
- No cross-service ORM relationships or database foreign keys are used.

## 4. Database Architecture and Migrations

The original monolithic database architecture was separated into independent service databases.

Users owns its user records and authentication data.

Recipes owns recipe records and associated tags. Recipe ownership is represented by the user ID without a cross-service foreign key.

Each service maintains its own Flask-Migrate/Alembic migration history.

The original root `migrations/` directory is retained as historical monolithic migration history. It is not used by the active service application factories.

## 5. Caching and Rate Limiting

### Flask-Caching

- Public recipe listing uses a 30-second cache.
- Recipe creation invalidates the public recipe cache.
- Successful recipe updates invalidate the public recipe cache.
- Recipe deletion invalidates the public recipe cache.

### Flask-Limiter

- User registration: 3 requests per minute.
- User login: 5 requests per minute.
- Recipe tag updates: 5 requests per minute.

## 6. API Behavior and Acceptance Criteria

### Authentication

- Registration creates regular user accounts.
- Passwords must contain at least 12 characters.
- Passwords are stored as secure hashes.
- Login validates credentials and issues a JWT.
- Invalid credentials return HTTP 401.

### Recipe Access

- `GET /recipes` is public and returns public recipes only.
- `GET /recipes/<recipe_id>` supports optional JWT authentication and enforces private recipe visibility.
- `GET /my-recipes` requires authentication and returns the authenticated user's recipes.
- Recipe creation assigns ownership using the authenticated user's identity.
- Recipe updates and deletion require authentication and enforce owner or administrator permissions.
- Unauthorized access to private recipes returns HTTP 404.
- Unauthorized modification or deletion of another user's recipe returns HTTP 403.

### Gateway Behavior

- Login requests are forwarded to Users.
- My-recipes requests are forwarded to Recipes.
- Missing Authorization headers are rejected.
- Downstream errors and unavailable service responses are represented through `recipes_status`.

## 7. Automated Testing

The project contains 27 automated tests organized by service:

- Gateway tests.
- Users service authentication tests.
- Recipes service tests.

Coverage includes:
- Application configuration.
- Authentication and JWT validation.
- User registration and login.
- Recipe creation and retrieval.
- Recipe updates and deletion.
- Ownership and authorization.
- Public and private recipe visibility.
- Service communication.
- Cache behavior.
- Database isolation.

Run the complete suite:

```bash
pytest -q
```

Verified fresh-clone result:

```text
27 passed
```

The fresh-clone verification included:
- Cloning the microservices branch.
- Creating a new virtual environment.
- Installing dependencies from `requirements.txt`.
- Configuring environment variables using `.env.example`.
- Running the complete test suite with all three services stopped.

## 8. Deliberately Excluded Functionality

The following functionality from the original monolith was intentionally excluded:

- Original root welcome endpoint (`GET /`).
- Asynchronous demonstration endpoint (`/recipes/async-demo`).
- Nutrition label endpoint (`/nutrition_label`).

The Gateway currently proxies only login and authenticated my-recipes requests. Registration and other recipe operations are handled directly by their respective services.

## 9. Refactoring Completion Status

Completed:
- Separated the original monolith into three Flask services.
- Established independent database ownership.
- Created independent service migration histories.
- Implemented Gateway-to-service communication.
- Established JWT-based authentication.
- Implemented internal service token validation.
- Preserved recipe ownership and authorization rules.
- Implemented service-specific application factories.
- Updated dependency management.
- Added automated tests for the service architecture.
- Updated repository ignore rules.
- Verified clean-clone dependency installation.
- Verified all 27 automated tests pass.

Remaining delivery steps:
- Finalize repository documentation.
- Review the complete Git diff.
- Push final documentation changes.
- Open and review the pull request from `microservices-work` into `main`.
- Merge after approval and successful checks.
- Clone the updated `main` branch and verify the final test suite.

## 10. Final Objective

The completed architecture demonstrates a transition from a monolithic Flask application to a service-oriented backend.

The project emphasizes:
- Microservice separation.
- Independent database ownership.
- Authentication and authorization.
- Secure inter-service communication.
- API design and resource ownership.
- Database migrations.
- Automated testing.
- Reproducible development environments.