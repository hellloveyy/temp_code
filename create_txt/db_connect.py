import os
import logging
from typing import Any, Iterable, List, Optional

from dotenv import load_dotenv

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except Exception as e:  # pragma: no cover - import error surfaced at runtime
    # 延迟到实际使用时报错，便于在未安装依赖时仍能加载模块
    psycopg2 = None  # type: ignore
    RealDictCursor = None  # type: ignore


# 加载 .env 环境变量
load_dotenv()

logger = logging.getLogger(__name__)


class PostgresDB:
    """
    PostgreSQL 数据库连接与操作类。

    - 默认从环境变量读取连接信息（前缀默认 `CONTENT_DB`）
      CONTENT_DB_HOST / CONTENT_DB_USER / CONTENT_DB_PASSWORD / CONTENT_DB_NAME / CONTENT_DB_PORT
    - 也可通过构造函数显式传入参数进行覆盖。

    用法示例：
        db = PostgresDB()  # 读取 CONTENT_DB_* 环境变量
        rows = db.execute_query("SELECT 1 AS n")
        db.close()

        with PostgresDB(env_prefix="CORE_DB") as core_db:
            core_db.execute_update("UPDATE table SET col = %s WHERE id = %s", ("v", 1))
    """

    def __init__(
        self,
        env_prefix: str = "CONTENT",
        host: Optional[str] = None,
        database: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        port: Optional[int] = None,
        autocommit: bool = True,
        connect_timeout: int = 5,
        statement_timeout_ms: int = 15000,
    ) -> None:
        if psycopg2 is None:
            raise ImportError(
                "psycopg2 is required. Please install 'psycopg2-binary'."
            )

        # 优先使用显式参数，其次读取环境变量
        self.host = host or os.getenv(f"{env_prefix}_DB_HOST")
        self.user = user or os.getenv(f"{env_prefix}_DB_USER")
        self.password = password or os.getenv(f"{env_prefix}_DB_PASSWORD")
        self.database = database or os.getenv(f"{env_prefix}_DB_NAME")
        raw_port = port or os.getenv(f"{env_prefix}_DB_PORT") or 5432
        try:
            self.port = int(raw_port)  # type: ignore[arg-type]
        except Exception:
            self.port = 5432

        # 基本校验
        if not all([self.host, self.user, self.password, self.database]):
            raise ValueError(
                "数据库连接信息不完整，请检查环境变量或构造参数是否完整"
            )

        self._connect_timeout = int(connect_timeout) if connect_timeout else 5
        self._statement_timeout_ms = int(statement_timeout_ms) if statement_timeout_ms else 15000

        self._conn = self._connect()
        self._conn.autocommit = autocommit

    # 作为上下文管理器使用
    def __enter__(self) -> "PostgresDB":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _connect(self):
        try:
            conn = psycopg2.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                dbname=self.database,
                port=self.port,
                cursor_factory=RealDictCursor,
                connect_timeout=self._connect_timeout,
                options=f"-c statement_timeout={self._statement_timeout_ms}",
            )
            return conn
        except Exception as e:
            logger.error(f"连接 PostgreSQL 失败: {e}")
            raise

    @property
    def connection(self):
        return self._conn

    def close(self) -> None:
        if getattr(self, "_conn", None):
            try:
                self._conn.close()
            finally:
                self._conn = None

    def execute_query(self, sql: str, params: Optional[Iterable[Any]] = None) -> Optional[List[dict]]:
        """
        执行 SELECT 查询，返回字典列表。
        发生异常时返回 None。
        """
        try:
            with self._conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()
        except Exception as e:
            logger.error(f"执行查询出错: {e}")
            self._safe_rollback()
            return None

    def execute_update(self, sql: str, params: Optional[Iterable[Any]] = None) -> Optional[int]:
        """
        执行 INSERT/UPDATE/DELETE，返回影响的行数。
        发生异常时返回 None。
        """
        try:
            with self._conn.cursor() as cur:
                cur.execute(sql, params)
                affected = cur.rowcount
                if not self._conn.autocommit:
                    self._conn.commit()
                return affected
        except Exception as e:
            logger.error(f"执行更新出错: {e}")
            self._safe_rollback()
            return None

    def execute_many(self, sql: str, seq_of_params: Iterable[Iterable[Any]]) -> Optional[int]:
        """
        批量执行，返回总影响的行数。
        发生异常时返回 None。
        """
        try:
            with self._conn.cursor() as cur:
                cur.executemany(sql, seq_of_params)
                affected = cur.rowcount
                if not self._conn.autocommit:
                    self._conn.commit()
                return affected
        except Exception as e:
            logger.error(f"批量执行出错: {e}")
            self._safe_rollback()
            return None

    def _safe_rollback(self) -> None:
        try:
            if self._conn and not self._conn.autocommit:
                self._conn.rollback()
        except Exception:
            pass


__all__ = ["PostgresDB"]
