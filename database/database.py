import sqlite3
import datetime
from typing import List, Optional, Dict
import discord
from .models import Application, LogEntry

class Database:
    def __init__(self, db_path: str = "data/wagner_bot.db"):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            # Таблица заявок
            conn.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    user_name TEXT NOT NULL,
                    nickname TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    real_name TEXT NOT NULL,
                    source TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    reason TEXT,
                    reviewer_id INTEGER,
                    reviewer_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    called_at TIMESTAMP,
                    approved_at TIMESTAMP,
                    rejected_at TIMESTAMP
                )
            """)

            # Таблица логов
            conn.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    user_name TEXT NOT NULL,
                    target_id INTEGER,
                    target_name TEXT,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def create_application(self, user: discord.Member, nickname: str, age: int,
                          real_name: str, source: str) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO applications
                (user_id, user_name, nickname, age, real_name, source, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            """, (user.id, str(user), nickname, age, real_name, source))

            app_id = cursor.lastrowid
            conn.commit()
            return app_id

    def get_application(self, app_id: int) -> Optional[Application]:
        with self.get_connection() as conn:
            row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
            return self._row_to_application(row) if row else None

    def get_user_applications(self, user_id: int) -> List[Application]:
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM applications
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (user_id,)).fetchall()
            return [self._row_to_application(row) for row in rows]

    def get_pending_applications(self) -> List[Application]:
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM applications
                WHERE status = 'pending'
                ORDER BY created_at ASC
            """).fetchall()
            return [self._row_to_application(row) for row in rows]

    def update_application_status(self, app_id: int, status: str,
                                 reviewer: discord.Member, reason: Optional[str] = None):
        with self.get_connection() as conn:
            now = datetime.datetime.now()
            update_fields = ["status = ?", "reviewer_id = ?", "reviewer_name = ?", "updated_at = ?"]
            params = [status, reviewer.id, str(reviewer), now]

            if reason:
                update_fields.append("reason = ?")
                params.append(reason)

            if status == 'called':
                update_fields.append("called_at = ?")
                params.append(now)
            elif status == 'approved':
                update_fields.append("approved_at = ?")
                params.append(now)
            elif status == 'rejected':
                update_fields.append("rejected_at = ?")
                params.append(now)

            params.append(app_id)
            query = f"UPDATE applications SET {', '.join(update_fields)} WHERE id = ?"
            conn.execute(query, params)
            conn.commit()

    def delete_application(self, app_id: int):
        with self.get_connection() as conn:
            conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
            conn.commit()

    def get_stats(self):
        with self.get_connection() as conn:
            # Основная статистика
            stats = conn.execute("""
                SELECT
                    COUNT(*) as total_applications,
                    SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) as approved_applications,
                    SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END) as rejected_applications,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_applications
                FROM applications
            """).fetchone()

            # Сегодняшние заявки
            today = datetime.datetime.now().date()
            today_apps = conn.execute("""
                SELECT COUNT(*) FROM applications
                WHERE DATE(created_at) = DATE(?)
            """, (today,)).fetchone()[0]

            # За неделю
            week_ago = (datetime.datetime.now() - datetime.timedelta(days=7)).date()
            week_apps = conn.execute("""
                SELECT COUNT(*) FROM applications
                WHERE DATE(created_at) >= DATE(?)
            """, (week_ago,)).fetchone()[0]

            # Среднее время обработки
            avg_time = conn.execute("""
                SELECT AVG(JULIANDAY(updated_at) - JULIANDAY(created_at))
                FROM applications
                WHERE status IN ('approved', 'rejected')
            """).fetchone()[0] or 0

            approval_rate = (stats['approved_applications'] / stats['total_applications'] * 100) if stats['total_applications'] > 0 else 0

            return {
                'total_applications': stats['total_applications'] or 0,
                'approved_applications': stats['approved_applications'] or 0,
                'rejected_applications': stats['rejected_applications'] or 0,
                'pending_applications': stats['pending_applications'] or 0,
                'average_processing_time': avg_time,
                'today_applications': today_apps,
                'week_applications': week_apps,
                'approval_rate': approval_rate
            }

    def add_log(self, action: str, user: discord.Member,
                target: Optional[discord.Member] = None, details: Optional[str] = None):
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO logs (action, user_id, user_name, target_id, target_name, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (action, user.id, str(user), target.id if target else None,
                  str(target) if target else None, details))
            conn.commit()

    def get_logs(self, limit: int = 100) -> List[LogEntry]:
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM logs
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,)).fetchall()
            return [self._row_to_log(row) for row in rows]

    def _row_to_application(self, row) -> Application:
        return Application(
            id=row['id'],
            user_id=row['user_id'],
            user_name=row['user_name'],
            nickname=row['nickname'],
            age=row['age'],
            real_name=row['real_name'],
            source=row['source'],
            status=row['status'],
            reason=row['reason'],
            reviewer_id=row['reviewer_id'],
            reviewer_name=row['reviewer_name'],
            created_at=datetime.datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None,
            called_at=datetime.datetime.fromisoformat(row['called_at']) if row['called_at'] else None,
            approved_at=datetime.datetime.fromisoformat(row['approved_at']) if row['approved_at'] else None,
            rejected_at=datetime.datetime.fromisoformat(row['rejected_at']) if row['rejected_at'] else None
        )

    def _row_to_log(self, row) -> LogEntry:
        return LogEntry(
            id=row['id'],
            action=row['action'],
            user_id=row['user_id'],
            user_name=row['user_name'],
            target_id=row['target_id'],
            target_name=row['target_name'],
            details=row['details'],
            created_at=datetime.datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )
