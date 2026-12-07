import os


def get_database_path():
    """
    Return the SQLite database path.

    The default file is the existing project database.
    Tests can set ESG_DATABASE_PATH to a temporary file
    so fixture runs do not change project records.
    """

    return os.environ.get("ESG_DATABASE_PATH", "esg_evidence.db")
