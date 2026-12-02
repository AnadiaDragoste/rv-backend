import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_LIFETIME = 30  # Minutes


class DevelopmentConfig(Config):
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    DEBUG = True


class TestingConfig(Config):
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL")
    TESTING = True


class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = (
        os.getenv("PRODUCTION_DATABASE_URL")
        or os.getenv("DATABASE_URL")
    )
    DEBUG = False