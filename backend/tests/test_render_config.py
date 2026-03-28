from app.core.config import Settings


def test_render_postgres_connection_string_is_normalized():
    settings = Settings(database_url='postgresql://user:password@db.render.com:5432/hospital_queue')
    assert settings.database_url == 'postgresql+psycopg://user:password@db.render.com:5432/hospital_queue'
