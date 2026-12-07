# REFACTOR PLAN

## 1. Responsbilities in app.py
- Defines all auth routes (register, login, etc.)
- Defines all recipe routes (Crud for recipes )
- Contains the business logic inside those routes (auth rules, recipe rules)
- Implements middleware (before_request auth checks)
- Defines auth decorators (required token, optional token)
- Talks directly to the SQL database
- Provides helper functins for password hashing
- Holds config like secret key and database filename

Total Responsibilites: 8

## 2. Target layout (files I plan to have)
- auth.py    # auth routes + auth logic + auth helpers
- recipes.py    # recipe routes + recipe logic
- db_access.py    # shared database helper functions
- config.py     # secret key, database filename, other config
- middleware.py   # before_request auth checks and related middleware

## 3. Acceptance list (public contract that must not change)
## Auth
- POST /login
  - Request body: JSON with `username` and `password`
  - On success: status 200, JSON like `{ "access_token": "<string>" }`
  - On bad credentials: status 401, JSON like `{ "error": "Invalid credentials" }`

### Recipes
- GET /recipes
  - Request body: none
  - On success: status 200, JSON like a list of recipe objects, e.g.
    `[{"id": 1, "title": "Pizza", "ingredients": "...", "instructions": "..."}, ...]`
  - On error (bad or missing token): status 401, JSON like `{ "error": "Missing or invalid token" }`


Total acceptance items: 2

## 4. Refactoring rule
The internal structure of the application can change, but the public contract must remain unchanged. All exsiting endpoints, HTTP methods,
request formats, and status codes must continue working as documented in the acceptance list.