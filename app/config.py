

class BaseConfig:
    DEBUG = False
    TESTING = False
    DATABASE = "recipes.db"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    DATABASE = "recipes_fresh.db"

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 30

class TestingConfig(BaseConfig):
    TESTING = True
    DATABASE = "recipes_test.db"

class ProductionConfig(BaseConfig):
    pass