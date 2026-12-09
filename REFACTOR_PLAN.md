## 1. Responsibilities in the old single-file app

Originally, a single module handled everything:

- Defined all auth routes (`/register`, `/login`)
- Defined all recipe routes (CRUD for recipes)
- Contained business logic inside the routes (auth rules, recipe rules)
- Implemented middleware (`before_request` auth checks)
- Defined auth decorators (required token, optional token)
- Talked directly to the SQL database
- Provided helper functions for password hashing
- Held config like secret keys and database filenames

Total responsibilities: 8

## 2. Target layout (current structure)

The refactor moves responsibilities into a Flask package with layers:

- `wsgi.py`  
  - Loads environment variables
  - Creates the Flask app with `create_app()`
  - Contains no routes, SQL, or config logic

- `app/__init__.py`  
  - Application factory `create_app`
  - Registers blueprints
  - Loads configuration

- `app/config.py`  
  - Configuration classes (database paths, JWT secret, debug flags)

- `app/db.py`  
  - Database connection helper `get_db`
  - Database initialization `init_db`

- `app/models.py` (data layer)  
  - Recipe queries: list public recipes, get by id, insert recipe, get recipes by owner  
  - User queries: insert user, get user by username

- `app/services/recipe_service.py` (service layer)  
  - Recipe validation rules  
  - Recipe-related operations that call `models`

- `app/services/auth_service.py` (service layer)  
  - Registration logic (validation, password hashing, call `insert_user`)  
  - Login logic (credential check via `get_user_by_username`)

- `app/routes/recipes.py` (HTTP layer)  
  - All recipe endpoints (`/recipes`, `/recipes/<id>`, `/my-recipes`, etc.)  
  - Uses `@token_required` or similar for auth  
  - Translates HTTP requests into service calls and JSON responses

- `app/routes/auth.py` (HTTP layer)  
  - Auth endpoints (`/register`, `/login`)  
  - Handles request JSON and response codes  
  - Calls `auth_service` for business logic

- Auth middleware / decorators  
  - Implemented once and reused across routes (e.g. `@token_required`)

  ## 3. Acceptance list (public contract)

These endpoints and their behavior must stay the same before and after the refactor.

### Auth

- `POST /login`
  - Request body: JSON with `username` and `password`.
  - On success:
    - Status: `200 OK`
    - Body: JSON like
      ```json
      {
        "id": 25,
        "username": "alice",
        "token": "<JWT string>"
      }
      ```
      (Field names must stay: `id`, `username`, `token`.)
  - On bad credentials:
    - Status: `401 Unauthorized`
    - Body: JSON like
      ```json
      { "error": "Invalid username or password" }
      ```

### Recipes

- `GET /recipes`
  - Request body: none.
  - On success:
    - Status: `200 OK`
    - Body: JSON list of recipe objects, for example:
      ```json
      [
        {
          "id": 1,
          "title": "Pizza",
          "ingredients": "...",
          "instructions": "...",
          "is_public": true
        }
      ]
      ```
  - If this endpoint requires auth in your app:
    - On missing or invalid token:
      - Status: `401 Unauthorized`
      - Body: JSON like
        ```json
        { "error": "Missing or invalid token" }
        ```

Total acceptance items: 2

## 4. Refactoring rule

The internal structure of the application can change, but the public contract must not.

- The same endpoint paths and HTTP methods must keep working.
- Request formats and required fields must stay the same.
- Response status codes and JSON field names must stay the same.

If behavior needs to change in the future, this document must be updated and treated as a new contract, not “just a refactor.”