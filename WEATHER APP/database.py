import sqlite3
from pathlib import Path


class SearchHistoryDB:
    def __init__(self, db_path: str | None = None):
        self.db_path = Path(db_path or Path(__file__).with_name("weather_history.db"))
        self._initialize()

    def _initialize(self) -> None:
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    city TEXT NOT NULL UNIQUE,
                    last_searched TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def add_search(self, city: str) -> None:
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO search_history(city, last_searched)
                VALUES(?, datetime('now'))
                ON CONFLICT(city) DO UPDATE SET last_searched = datetime('now')
                """,
                (city.lower().strip(),),
            )
            connection.commit()

    def get_history(self) -> list[str]:
        with sqlite3.connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT city FROM search_history ORDER BY last_searched DESC"
            ).fetchall()
        return [row[0].title() for row in rows]

    def clear_history(self) -> None:
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("DELETE FROM search_history")
            connection.commit()
