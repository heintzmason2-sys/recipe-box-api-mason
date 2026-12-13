# Recipe Box API — Refactor Plan

## 1. Original Application Responsibilities

The original application concentrated multiple responsibilities in a single module:

1. Authentication routes (registration and login).
2. Recipe routes (CRUD operations).
3. Business logic and validation.
4. Authentication middleware and decorators.
5. Database queries and persistence.
6. Password hashing and verification.
7. JWT creation and verification.
8. Application configuration and initialization.

The objective of this refactor is to separate these responsibilities into maintainable components without unintentionally changing application behavior.

## 2. Current Application Architecture

The application uses a Flask package structure and application factory.

### Application initialization

**app/__init__.py**
- Application factory: `create_app()`.
- Environment variable loading.
- Configuration loading.
- Extension initialization.
- Blueprint registration.

### Configuration

**app/config.py**
- Base configuration.
- Development configuration.
- Testing configuration.
- Production configuration.
- Cache configuration.

### Extensions

**app/extensions.py**
- Flask-SQLAlchemy.
- Flask-Migrate.
- Flask-Caching.
- Flask-Limiter.

### Authentication

**app/auth/__init__.py**
- Python package initializer.

**app/auth/decorators.py**
- `token_required`.
- `optional_token`.
- JWT validation and authenticated-user context.

**app/routes/auth.py**
- Authentication blueprint.
- Registration endpoint.
- Login endpoint.
- Password hashing.
- JWT creation.

### Data layer

**app/models.py**
- SQLAlchemy ORM models.
- User model.
- Recipe model.
- Database relationships and model definitions.

### Service layer

**app/services/recipe_service.py**
- Recipe visibility authorization.
- Recipe management authorization.
- Recipe payload validation.
- Public recipe retrieval.
- User-specific recipe retrieval.
- Individual recipe retrieval.

### Serialization

**app/serializers.py**
- Recipe-to-dictionary serialization.
- Consistent recipe response structure.

### HTTP layer

**app/routes/auth.py**
- Registration.
- Login.

**app/routes/recipes.py**
- Public recipe listing.
- Individual recipe retrieval.
- User-owned recipe listing.
- Recipe creation.
- Recipe updates.
- Recipe deletion.
- Request handling and HTTP responses.
- Database persistence for recipe mutations.
- Cache invalidation after successful mutations.

### Testing

**tests/conftest.py**
- Flask application fixture.
- Test client fixture.
- Isolated temporary SQLite database.

**tests/test_recipes.py**
- Authentication tests.
- Registration validation tests.
- Recipe creation and retrieval tests.
- Recipe update tests.
- Recipe ownership and authorization tests.
- Recipe validation tests.
- Cache invalidation tests.

## 3. Refactoring Objectives

The architectural objectives are:

1. Keep HTTP routes focused on request handling and responses.
2. Keep reusable business rules in appropriate service modules.
3. Keep authentication logic reusable and separate from individual endpoints.
4. Keep serialization separate from route implementations.
5. Keep configuration centralized.
6. Initialize extensions through the application factory.
7. Avoid unnecessary circular imports.
8. Maintain isolated and reliable automated tests.
9. Preserve existing API behavior.
10. Avoid unnecessary architectural complexity.

## 4. API Acceptance Contract

The API's existing behavior must be preserved unless an intentional change is approved.

### Authentication

**POST /auth/register**
- Accepts registration information.
- Successful registration returns HTTP 201.
- Duplicate registration and invalid input retain their existing error behavior.

**POST /auth/login**
- Accepts username and password.
- Successful login returns HTTP 200.
- Returns a JWT.
- Invalid credentials retain their existing error behavior.

### Recipes

**GET /recipes**
- Public recipe listing.
- Returns HTTP 200.
- JSON response contains a `recipes` array.
- Public recipe data reflects database changes after cache invalidation.

**GET /recipes/<recipe_id>**
- Retrieves an individual recipe.
- Supports optional authentication.
- Enforces private recipe visibility.

**GET /my-recipes**
- Retrieves recipes associated with the authenticated user.
- Requires authentication.

**POST /recipes**
- Creates a recipe.
- Requires authentication.
- Validates recipe input.
- Successful creation returns HTTP 201.
- Invalidates the public recipe cache.

**PATCH /recipes/<recipe_id>**
- Updates an authorized recipe.
- Requires authentication.
- Validates partial updates.
- Enforces recipe ownership or administrator authorization.
- Invalidates the public recipe cache after successful updates.

**DELETE /recipes/<recipe_id>**
- Deletes an authorized recipe.
- Requires authentication.
- Enforces recipe ownership or administrator authorization.
- Returns HTTP 204 after successful deletion.
- Invalidates the public recipe cache.

Exact request schemas, response bodies, and error codes should remain consistent with the existing implementation and automated tests.

## 5. Caching and Rate Limiting

### Flask-Caching

- Public recipe listing is cached for 30 seconds.
- Successful recipe creation invalidates the public recipe cache.
- Successful recipe updates invalidate the public recipe cache.
- Successful recipe deletion invalidates the public recipe cache.
- Automated tests verify cache invalidation after mutations.

### Flask-Limiter

- Registration and login retain their configured rate limits.
- Development and testing behavior should remain predictable.
- Production rate-limit storage should be reviewed separately before deployment.

## 6. Testing Requirements

The automated test suite currently contains 22 tests.

Coverage includes:

- Authentication success and failure.
- Registration validation.
- Recipe creation and retrieval.
- Authenticated recipe operations.
- Recipe update validation.
- Recipe ownership enforcement.
- Unauthorized update and deletion attempts.
- Public recipe visibility.
- Cache invalidation.
- Temporary database isolation.

The complete suite must run successfully using:

`python -m pytest -q`

A clean test run should have no failures or warnings.

## 7. Refactoring Rules

1. Preserve existing endpoint paths and HTTP methods.
2. Preserve request formats and required fields.
3. Preserve response structures, status codes, and JSON field names.
4. Avoid changing unrelated functionality.
5. Diagnose before editing.
6. Make one logical change at a time.
7. Run relevant tests after each change.
8. Run the complete test suite before committing.
9. Document architectural changes as the application evolves.
10. Avoid refactoring code solely for cosmetic reasons.

## 8. Completion Criteria

The refactor is considered complete when:

- Application responsibilities are appropriately separated.
- Application initialization remains centralized.
- Database access uses Flask-SQLAlchemy.
- Authentication and authorization remain functional.
- Recipe validation is centralized.
- Recipe serialization is separated.
- Cache invalidation works correctly.
- Automated tests cover critical behavior.
- The API contract is documented accurately.
- The complete test suite passes without warnings.
- Git changes have been reviewed.
- Changes are committed and pushed to the main branch.