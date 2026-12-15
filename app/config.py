

class BaseConfig:
    DEBUG = False
    TESTING = False
    DATABASE = "recipes.db"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    DATABASE = "recipes_fresh.db"

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 30
    SLOW_SERVICE_BASE_URL = "http://localhost:5001"

class TestingConfig(BaseConfig):
    TESTING = True
    DATABASE = "recipes_test.db"

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 30

class ProductionConfig(BaseConfig):
    pass