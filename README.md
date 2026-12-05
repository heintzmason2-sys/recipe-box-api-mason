# Recipe Box API

A RESTful API built with Python, Flask, and SQLite that allows users to create, manage, and share recipes with authentication, role-based authorization, and resource ownership controls.

Originally developed as part of the Maestro Software Engineering BE104 course, this project has been expanded into an independent backend development project focused on REST API design, authentication, database management, and application security.

## Features

### Authentication
- User registration and login.
- Secure password hashing using Werkzeug.
- JWT-based authentication.
- HS256 token signatures.
- One-hour token expiration.
- Protected API endpoints.

### Authorization
- Role-based access control with user and admin roles.
- Recipe ownership enforcement.
- Public and private recipe visibility.
- Administrators can manage recipes belonging to other users.
- Unauthorized access to private recipes is restricted.

### API Functionality
- Create, read, update, and delete recipes.
- Retrieve public recipes.
- Retrieve individual recipes.
- Retrieve personally owned recipes.
- Input validation and appropriate HTTP status codes.
- Duplicate account and recipe detection.

### Database and Security
- SQLite database.
- Foreign-key enforcement.
- Parameterized SQL queries.
- Environment-based configuration.
- Automated testing with pytest.
- Manual authentication and authorization testing using cURL.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Flask | REST API framework |
| SQLite | Relational database |
| PyJWT | JWT authentication |
| Werkzeug | Password hashing and verification |
| python-dotenv | Environment variable management |
| pytest | Automated testing |
| cURL | HTTP requests and API testing |

## Project Structure

```text
recipe-box-api/
│
├── app.py
├── init_db.py
├── password_hash_demo.py
├── requirements.txt
├── Security_notes.md
├── README.md
├── .gitignore
│
└── tests/
    ├── conftest.py
    └── test_recipes.py
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/heintzmason2-sys/recipe-box-api-mason.git
cd recipe-box-api-mason
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Environment Configuration

The application requires a JWT secret to sign and verify authentication tokens.

Create a `.env` file in the project root:

```env
JWT_SECRET=your-generated-secret
FLASK_DEBUG=1
```

Generate a secure random secret:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Replace `your-generated-secret` with the generated value.

`FLASK_DEBUG=1` enables Flask debug mode during local development. It should not be enabled in production.

**Important:** Never commit your `.env` file or expose your JWT secret.

## Database Initialization

Initialize the SQLite database:

```bash
python init_db.py
```

This creates `recipes.db` and seeds the initial recipe data.

## Running the Application

Start the Flask development server:

```bash
python app.py
```

The API will be available at:

```text
http://127.0.0.1:5000
```

Verify that the API is responding:

```bash
curl http://127.0.0.1:5000/
```

Expected response:

```json
{
  "message": "Recipe Box API",
  "recipes": "/recipes"
}
```

## API Documentation

### Endpoint Reference

| Method | Endpoint | Authentication | Ownership / Access Control | Success Status |
|---|---|---|---|---|
| GET | `/` | No | Public | 200 |
| POST | `/register` | No | Creates regular user | 201 |
| POST | `/login` | No | Verifies credentials | 200 |
| GET | `/recipes` | No | Public recipes only | 200 |
| GET | `/recipes/<id>` | Optional | Public, owner, or admin | 200 |
| GET | `/my-recipes` | Required | Authenticated user's recipes | 200 |
| POST | `/recipes` | Required | Assigns ownership to current user | 201 |
| PATCH | `/recipes/<id>` | Required | Owner or admin | 200 |
| DELETE | `/recipes/<id>` | Required | Owner or admin | 204 |

### HTTP Status Codes

| Status | Description |
|---|---|
| 200 | Request successful |
| 201 | Resource successfully created |
| 204 | Resource successfully deleted |
| 400 | Invalid request or input |
| 401 | Missing, invalid, or expired authentication token; invalid login credentials |
| 403 | Authenticated user does not have permission |
| 404 | Resource not found or inaccessible |
| 409 | Duplicate username, email, or recipe title |

## Authentication and Authorization

### User Registration

Register a new account:

```bash
curl -X POST http://127.0.0.1:5000/register \
-H "Content-Type: application/json" \
-d '{"username":"mason","email":"mason@example.com","password":"ExamplePassword123!"}'
```

Passwords must contain at least 12 characters.

New accounts receive the default `user` role. The registration endpoint does not allow users to assign themselves administrator privileges.

### User Login

Authenticate using your registered credentials:

```bash
curl -X POST http://127.0.0.1:5000/login \
-H "Content-Type: application/json" \
-d '{"username":"mason","password":"ExamplePassword123!"}'
```

A successful login returns a JWT.

### Using the Authentication Token

Protected endpoints require a JWT in the Authorization header:

```text
Authorization: Bearer YOUR_TOKEN
```

Tokens expire after one hour.

### Authorization Rules

- Anonymous visitors can retrieve public recipes.
- Authenticated users can create recipes.
- Recipe ownership is assigned using the authenticated user's identity.
- Recipe owners can update and delete their own recipes.
- Administrators can update and delete recipes belonging to other users.
- Unauthorized users cannot access private recipes.
- Authenticated users can retrieve their own public and private recipes through `/my-recipes`.

Private recipes return `404 Not Found` when accessed by unauthorized users to avoid revealing their existence.

Update and delete attempts against another user's existing recipe return `403 Forbidden`.

## Running Automated Tests

This project uses pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -v
```

The current automated test suite contains 14 tests covering application configuration, database isolation, authentication, registration, input validation, and recipe functionality.

## cURL Security Testing

The following examples demonstrate how to manually test authentication, recipe visibility, and ownership enforcement.

Start the Flask server in one terminal and execute these commands in a second terminal.

### 1. Register Two Test Users

Register User A:

```bash
curl -X POST http://127.0.0.1:5000/register \
-H "Content-Type: application/json" \
-d '{"username":"user_a","email":"user_a@example.com","password":"SecurePassword123!"}'
```

Register User B:

```bash
curl -X POST http://127.0.0.1:5000/register \
-H "Content-Type: application/json" \
-d '{"username":"user_b","email":"user_b@example.com","password":"SecurePassword456!"}'
```

Expected status: `201 Created`.

Use unique usernames and email addresses if repeating these tests against an existing database.

### 2. Authenticate Both Users

Log in as User A and store the JWT:

```bash
TOKEN_A=$(curl -s -X POST http://127.0.0.1:5000/login \
-H "Content-Type: application/json" \
-d '{"username":"user_a","password":"SecurePassword123!"}' \
| python -c "import sys,json; print(json.load(sys.stdin)['token'])")
```

Log in as User B:

```bash
TOKEN_B=$(curl -s -X POST http://127.0.0.1:5000/login \
-H "Content-Type: application/json" \
-d '{"username":"user_b","password":"SecurePassword456!"}' \
| python -c "import sys,json; print(json.load(sys.stdin)['token'])")
```

Both commands store the JWTs in shell variables.

### 3. Create a Private Recipe

Create a private recipe owned by User A:

```bash
curl -X POST http://127.0.0.1:5000/recipes \
-H "Content-Type: application/json" \
-H "Authorization: Bearer $TOKEN_A" \
-d '{"title":"User A Private Recipe","ingredients":"eggs, cheese, spinach","instructions":"Cook everything together.","is_public":false}'
```

Expected status: `201 Created`.

### 4. Create a Public Recipe

```bash
curl -X POST http://127.0.0.1:5000/recipes \
-H "Content-Type: application/json" \
-H "Authorization: Bearer $TOKEN_A" \
-d '{"title":"User A Public Recipe","ingredients":"chicken, rice, garlic","instructions":"Cook chicken and serve with rice.","is_public":true}'
```

Expected status: `201 Created`.

### 5. Test Anonymous Access

Retrieve public recipes without authentication:

```bash
curl http://127.0.0.1:5000/recipes
```

Expected behavior: Only public recipes are returned.

Attempt to retrieve a private recipe without authentication:

```bash
curl -i http://127.0.0.1:5000/recipes/RECIPE_ID
```

Expected status: `404 Not Found`.

Replace `RECIPE_ID` with the private recipe's actual ID.

### 6. Test Cross-User Access

Attempt to access User A's private recipe using User B's JWT:

```bash
curl -i http://127.0.0.1:5000/recipes/RECIPE_ID \
-H "Authorization: Bearer $TOKEN_B"
```

Expected status: `404 Not Found`.

Attempt to modify User A's recipe using User B's JWT:

```bash
curl -i -X PATCH http://127.0.0.1:5000/recipes/RECIPE_ID \
-H "Content-Type: application/json" \
-H "Authorization: Bearer $TOKEN_B" \
-d '{"title":"Unauthorized Update"}'
```

Expected status: `403 Forbidden`.

Attempt to delete User A's recipe using User B's JWT:

```bash
curl -i -X DELETE http://127.0.0.1:5000/recipes/RECIPE_ID \
-H "Authorization: Bearer $TOKEN_B"
```

Expected status: `403 Forbidden`.

### 7. Test Authentication Enforcement

Attempt to create a recipe without a token:

```bash
curl -i -X POST http://127.0.0.1:5000/recipes \
-H "Content-Type: application/json" \
-d '{"title":"Unauthorized Recipe","ingredients":"eggs","is_public":true}'
```

Expected status: `401 Unauthorized`.

Attempt to create a recipe with an invalid token:

```bash
curl -i -X POST http://127.0.0.1:5000/recipes \
-H "Content-Type: application/json" \
-H "Authorization: Bearer fake.invalid.token" \
-d '{"title":"Fake Token Recipe","ingredients":"eggs","is_public":true}'
```

Expected status: `401 Unauthorized`.

### 8. Test Owner Access

Retrieve User A's own private recipe:

```bash
curl -i http://127.0.0.1:5000/recipes/RECIPE_ID \
-H "Authorization: Bearer $TOKEN_A"
```

Expected status: `200 OK`.

Retrieve User A's own recipes:

```bash
curl -i http://127.0.0.1:5000/my-recipes \
-H "Authorization: Bearer $TOKEN_A"
```

Expected behavior: Both public and private recipes belonging to User A are returned.

Retrieve User B's recipes:

```bash
curl -i http://127.0.0.1:5000/my-recipes \
-H "Authorization: Bearer $TOKEN_B"
```

Expected behavior: Only User B's recipes are returned. An account without recipes receives an empty array.

### Security Test Summary

The manual security checks verify:

- Anonymous access is restricted to public recipes.
- Private recipes are protected from unauthorized access.
- Authentication does not automatically grant authorization.
- Recipe ownership is enforced during update and deletion.
- Missing and invalid JWTs are rejected.
- Owners retain access to their own private resources.
- Users cannot retrieve another user's private recipes through `/my-recipes`.

## Security Considerations

Security measures implemented in this project include:

- Password hashing using Werkzeug.
- JWT signing and verification using HS256.
- One-hour token expiration.
- User identity and role verification during authentication.
- Ownership checks for recipe modification and deletion.
- Restricted access to private recipes.
- Parameterized SQL queries to prevent SQL injection.
- SQLite foreign-key enforcement.
- Environment variables for sensitive configuration.
-
