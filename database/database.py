import sqlite3
import datetime
from typing import List, Optional, Tuple, Dict
from .models import Application, LogEntry
import discord

class Database:
    # ... существующий код ...

    def get_weekly_stats(self) -> Dict[int, int]:
        """Получает статистику по дням недели"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    CAST(strftime('%w', created_at) AS INTEGER) as day_of_week,
                    COUNT(*) as count
                FROM applications
                WHERE created_at >= DATE('now', '-30 days')
                GROUP BY day_of_week
                ORDER BY day_of_week
            """)

            stats = {}
            for row in cursor:
                # SQLite возвращает 0-6 где 0=воскресенье
                day_num = row['day_of_week']
                # Конвертируем в 0=понедельник, 6=воскресенье
                day_num = (day_num + 6) % 7 if day_num == 0 else day_num - 1
                stats[day_num] = row['count']

            return stats

    def init_db(self):
        """Инициализирует таблицы базы данных"""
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

            # Таблица статистики
            conn.execute("""
                CREATE TABLE IF NOT EXISTS stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    total_applications INTEGER DEFAULT 0,
                    approved_applications INTEGER DEFAULT 0,
                    rejected_applications INTEGER DEFAULT 0,
                    pending_applications INTEGER DEFAULT 0,
                    average_processing_time REAL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Создаем начальную запись статистики
            conn.execute("""
                INSERT OR IGNORE INTO stats (id, total_applications)
                VALUES (1, 0)
            """)

            conn.commit()

    # ========== Методы для заявок ==========

    def create_application(self, user: discord.Member, nickname: str, age: int,
                          real_name: str, source: str) -> int:
        """Создает новую заявку"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO applications
                (user_id, user_name, nickname, age, real_name, source, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            """, (user.id, str(user), nickname, age, real_name, source))

            app_id = cursor.lastrowid

            # Обновляем статистику
            conn.execute("""
                UPDATE stats
                SET total_applications = total_applications + 1,
                    pending_applications = pending_applications + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """)

            conn.commit()
            return app_id

    def get_application(self, app_id: int) -> Optional[Application]:
        """Получает заявку по ID"""
        with self.get_connection() as conn:
            row = conn.execute("""
                SELECT * FROM applications WHERE id = ?
            """, (app_id,)).fetchone()

            if row:
                return self._row_to_application(row)
            return None

    def get_user_applications(self, user_id: int) -> List[Application]:
        """Получает все заявки пользователя"""
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM applications
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (user_id,)).fetchall()

            return [self._row_to_application(row) for row in rows]

    def get_pending_applications(self) -> List[Application]:
        """Получает все ожидающие заявки"""
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM applications
                WHERE status = 'pending'
                ORDER BY created_at ASC
            """).fetchall()

            return [self._row_to_application(row) for row in rows]

    def update_application_status(self, app_id: int, status: str,
                                 reviewer: discord.Member, reason: Optional[str] = None):
        """Обновляет статус заявки"""
        with self.get_connection() as conn:
            now = datetime.datetime.now()
            update_fields = []
            params = []

            update_fields.append("status = ?")
            params.append(status)

            update_fields.append("reviewer_id = ?")
            params.append(reviewer.id)

            update_fields.append("reviewer_name = ?")
            params.append(str(reviewer))

            update_fields.append("updated_at = ?")
            params.append(now)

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

            query = f"""
                UPDATE applications
                SET {', '.join(update_fields)}
                WHERE id = ?
            """

            conn.execute(query, params)

            # Обновляем статистику
            if status in ['approved', 'rejected']:
                conn.execute("""
                    UPDATE stats
                    SET pending_applications = pending_applications - 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = 1
                """)

                if status == 'approved':
                    conn.execute("""
                        UPDATE stats
                        SET approved_applications = approved_applications + 1
                        WHERE id = 1
                    """)
                elif status == 'rejected':
                    conn.execute("""
                        UPDATE stats
                        SET rejected_applications = rejected_applications + 1
                        WHERE id = 1
                    """)

            conn.commit()

    def delete_application(self, app_id: int):
        """Удаляет заявку"""
        with self.get_connection() as conn:
            # Получаем статус для обновления статистики
            row = conn.execute("SELECT status FROM applications WHERE id = ?", (app_id,)).fetchone()

            conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))

            # Обновляем статистику
            if row and row['status'] == 'pending':
                conn.execute("""
                    UPDATE stats
                    SET pending_applications = pending_applications - 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = 1
                """)

            conn.commit()

    # ========== Методы для логов ==========

    def add_log(self, action: str, user: discord.Member,
                target: Optional[discord.Member] = None, details: Optional[str] = None):
        """Добавляет запись в лог"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO logs (action, user_id, user_name, target_id, target_name, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                action,
                user.id,
                str(user),
                target.id if target else None,
                str(target) if target else None,
                details
            ))
            conn.commit()

    def get_logs(self, limit: int = 100) -> List[LogEntry]:
        """Получает последние записи логов"""
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM logs
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [self._row_to_log(row) for row in rows]

    def get_user_logs(self, user_id: int, limit: int = 50) -> List[LogEntry]:
        """Получает логи по пользователю"""
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM logs
                WHERE user_id = ? OR target_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (user_id, user_id, limit)).fetchall()

            return [self._row_to_log(row) for row in rows]

    # ========== Методы для статистики ==========

    def get_stats(self):
        """Получает статистику"""
        with self.get_connection() as conn:
            row = conn.execute("SELECT * FROM stats WHERE id = 1").fetchone()

            # Дополнительная статистика
            applications_data = conn.execute("""
                SELECT
                    COUNT(*) as total,
                    AVG(JULIANDAY(updated_at) - JULIANDAY(created_at)) as avg_time
                FROM applications
                WHERE status IN ('approved', 'rejected')
            """).fetchone()

            today = datetime.datetime.now().date()
            today_apps = conn.execute("""
                SELECT COUNT(*) FROM applications
                WHERE DATE(created_at) = DATE(?)
            """, (today,)).fetchone()[0]

            week_ago = (datetime.datetime.now() - datetime.timedelta(days=7)).date()
            week_apps = conn.execute("""
                SELECT COUNT(*) FROM applications
                WHERE DATE(created_at) >= DATE(?)
            """, (week_ago,)).fetchone()[0]

            return {
                'total_applications': row['total_applications'] if row else 0,
                'approved_applications': row['approved_applications'] if row else 0,
                'rejected_applications': row['rejected_applications'] if row else 0,
                'pending_applications': row['pending_applications'] if row else 0,
                'average_processing_time': applications_data['avg_time'] or 0,
                'today_applications': today_apps,
                'week_applications': week_apps,
                'approval_rate': (
                    (row['approved_applications'] / row['total_applications'] * 100)
                    if row and row['total_applications'] > 0 else 0
                )
            }

    # ========== Вспомогательные методы ==========

    def _row_to_application(self, row) -> Application:
        """Конвертирует строку БД в объект Application"""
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
        """Конвертирует строку БД в объект LogEntry"""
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
