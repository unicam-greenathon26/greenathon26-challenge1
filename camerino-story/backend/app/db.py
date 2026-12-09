from contextlib import contextmanager

from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

_pool: ConnectionPool | None = None


def _configure(conn):
    register_vector(conn)


def get_pool() -> ConnectionPool:
    """Pool lazy: viene creato alla prima richiesta, così l'app parte anche senza Postgres."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            settings.database_url,
            min_size=1,
            max_size=10,
            open=False,
            configure=_configure,
            kwargs={"row_factory": dict_row},
        )
        _pool.open(wait=True, timeout=10)
    return _pool


@contextmanager
def get_conn():
    """Context manager: `with get_conn() as conn:` -> connessione psycopg con row dict e vector registrato.
    Fa commit a fine blocco (rollback se eccezione)."""
    with get_pool().connection() as conn:
        yield conn
