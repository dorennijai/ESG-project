import os
import sqlite3
from datetime import datetime, timezone

from engines.database import get_database_path


def backup_database(destination_directory="backups"):
    source_path = get_database_path()
    if not os.path.isfile(source_path):
        raise FileNotFoundError(f"Database does not exist: {source_path}")

    os.makedirs(destination_directory, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination_path = os.path.join(
        destination_directory,
        f"esg_evidence_{timestamp}.db",
    )

    source = sqlite3.connect(source_path)
    destination = sqlite3.connect(destination_path)
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()

    if os.path.getsize(destination_path) == 0:
        raise RuntimeError("Database backup produced an empty file.")

    return destination_path
