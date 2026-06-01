"""Async SQLite helper with a tiny query API."""
import aiosqlite, os, pathlib
from config import DB_PATH

SCHEMA_PATH = pathlib.Path(__file__).with_name("schema.sql")

class DB:
    _conn: aiosqlite.Connection | None = None

    @classmethod
    async def connect(cls):
        if cls._conn is None:
            cls._conn = await aiosqlite.connect(DB_PATH)
            cls._conn.row_factory = aiosqlite.Row
            await cls._conn.execute("PRAGMA foreign_keys = ON;")
            await cls._conn.executescript(SCHEMA_PATH.read_text())
            await cls._conn.commit()
        return cls._conn

    @classmethod
    async def close(cls):
        if cls._conn:
            await cls._conn.close()
            cls._conn = None

    @classmethod
    async def execute(cls, sql, params=()):
        conn = await cls.connect()
        cur = await conn.execute(sql, params)
        await conn.commit()
        return cur

    @classmethod
    async def fetchone(cls, sql, params=()):
        conn = await cls.connect()
        async with conn.execute(sql, params) as cur:
            return await cur.fetchone()

    @classmethod
    async def fetchall(cls, sql, params=()):
        conn = await cls.connect()
        async with conn.execute(sql, params) as cur:
            return await cur.fetchall()
