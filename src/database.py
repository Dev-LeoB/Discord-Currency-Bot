from dataclasses import dataclass

import aiosqlite


@dataclass(frozen=True)
class Profile:
    user_id: int
    country: str
    city: str
    currency_code: str
    timezone: str
    decimal_separator: str


class Database:
    def __init__(self, path):
        self.path = path

    async def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS profiles (
                    user_id INTEGER PRIMARY KEY,
                    country TEXT NOT NULL,
                    city TEXT NOT NULL,
                    currency_code TEXT NOT NULL,
                    timezone TEXT NOT NULL,
                    decimal_separator TEXT NOT NULL CHECK (decimal_separator IN ('.', ','))
                )
            """)
            # Older databases constrained language to English and Spanish.
            await db.execute("BEGIN IMMEDIATE")
            async with db.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='preferences'"
            ) as cursor:
                schema = await cursor.fetchone()
            migrate = schema and "CHECK" in schema[0].upper()
            if migrate:
                await db.execute("ALTER TABLE preferences RENAME TO old_preferences")
            await db.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    user_id INTEGER PRIMARY KEY,
                    language TEXT NOT NULL
                )
            """)
            if migrate:
                await db.execute("""
                    INSERT INTO preferences (user_id, language)
                    SELECT user_id, language FROM old_preferences
                """)
                await db.execute("DROP TABLE old_preferences")
            await db.commit()

    async def get(self, user_id):
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                "SELECT user_id, country, city, currency_code, timezone, decimal_separator "
                "FROM profiles WHERE user_id = ?", (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
        return Profile(*row) if row else None

    async def save(self, profile):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("""
                INSERT INTO profiles (user_id, country, city, currency_code, timezone, decimal_separator)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    country=excluded.country, city=excluded.city,
                    currency_code=excluded.currency_code, timezone=excluded.timezone,
                    decimal_separator=excluded.decimal_separator
            """, (profile.user_id, profile.country, profile.city, profile.currency_code,
                  profile.timezone, profile.decimal_separator))
            await db.commit()

    async def language(self, user_id):
        async with aiosqlite.connect(self.path) as db:
            async with db.execute("SELECT language FROM preferences WHERE user_id = ?", (user_id,)) as cursor:
                row = await cursor.fetchone()
        return row[0] if row else "en"

    async def save_language(self, user_id, language):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("""
                INSERT INTO preferences (user_id, language) VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET language=excluded.language
            """, (user_id, language))
            await db.commit()
