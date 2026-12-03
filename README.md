# Recipe Box API

A Flask + SQLite REST API for managing recipes with user authentication, authorization, and ownership controls.

Originally developed as part of the Maestro Software Engineering BE104 course, this personal fork expands on the original project by implementing secure authentication, password hashing, JSON Web Tokens (JWT), role-based access control, and private recipe management.

## Features

- **User registration and login** with hashed passwords.
- **JWT authentication** using HS256 signatures and one-hour token expiration.
- **Role-based access control** with user and admin roles.
- **Recipe ownership** so users can manage their own recipes.
- **Public and private recipes** with visibility restrictions.
- **Full CRUD operations** (Create, Read, Update, Delete).
- **Input validation** and appropriate HTTP status codes.
- **SQLite database** with foreign-key enforcement.
- **Parameterized SQL queries** to protect against SQL injection.

## Technologies

- Python
- Flask
- SQLite
- PyJWT
- python-dotenv
- Werkzeug password hashing

## Installation

Clone the repository:

```bash
git clone https://github.com/heintzmason2-sys/recipe-box-api-mason.git
cd recipe-box-api-mason
```

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the project root:

```env
JWT_SECRET=your-generated-secret
FLASK_DEBUG=1
```

Generate a strong JWT secret using:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Replace `your-generated-secret` with the generated value.

Never commit your `.env` file or expose your JWT secret.

## Running the Application

Initialize the database:

```bash
python init_db.py
```

Start the Flask development server:

```bash
python app.py
```

The API will be available at:

`http://127.0.0.1:5000`

## API Endpoints

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| POST | `/register` | Register a new user | No |
| POST | `/login` | Authenticate and receive a JWT | No |
| GET | `/recipes` | Retrieve public recipes | No |
| GET | `/recipes/<id>` | Retrieve an individual recipe | Optional |
| POST | `/recipes` | Create a recipe | Required |
| PATCH | `/recipes/<id>` | Update a recipe | Required |
| DELETE | `/recipes/<id>` | Delete a recipe | Required |
| GET | `/my-recipes` | Retrieve your own recipes | Required |

## Authentication

Register an account:

```bash
curl -X POST http://127.0.0.1:5000/register \
-H "Content-Type: application/json" \
-d '{"username":"mason","email":"mason@example.com","password":"ExamplePassword123!"}'
```

Log in:

```bash
curl -X POST http://127.0.0.1:5000/login \
-H "Content-Type: application/json" \
-d '{"username":"mason","password":"ExamplePassword123!"}'
```

The login endpoint returns a JWT.

For protected endpoints, include the token in the Authorization header:

```bash
-H "Authorization: Bearer YOUR_TOKEN"
```

## Authorization Rules

- Anonymous visitors can retrieve public recipes.
- Authenticated users can create recipes.
- Recipe owners can update and delete their own recipes.
- Administrators can access and manage recipes belonging to other users.
- Private recipes are not accessible to unauthorized users.
- Users can retrieve their own public and private recipes through `/my-recipes`.

## HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Resource successfully deleted |
| 400 | Invalid request or input |
| 401 | Authentication required or invalid credentials |
| 403 | Insufficient permissions |
| 404 | Resource not found or inaccessible |
| 409 | Duplicate resource conflict |

## Project Structure

```text
recipe-box-api-mason/
├── app.py
├── init_db.py
├── password_hash_demo.py
├── requirements.txt
├── Security_notes.md
├── README.md
└── .gitignore
```

## Security Considerations

- Passwords are hashed before being stored.
- JWTs are signed and verified using HS256.
- Tokens expire after one hour.
- User roles are retrieved from the database during authentication.
- SQL queries use parameterized statements.
- Private recipe access is restricted by ownership and role.
- Environment variables are used for sensitive configuration.
- SQLite foreign-key enforcement is enabled.

## Project Background

This repository began as a BE104 course project and has been expanded as an independent learning project.

The goal is to strengthen practical backend development skills through authentication, database design, API security, and access-control implementation.