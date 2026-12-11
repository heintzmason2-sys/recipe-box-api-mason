

class BaseConfig:
    DEBUG = False
    TESTING = False
    DATABASE = "recipes.db"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    DATABASE = "recipes.db"

class TestingConfig(BaseConfig):
    TESTING = True
    DATABASE = "recipes_test.db"

class ProductionConfig(BaseConfig):
    pass