import logging
import colorama
from colorama import Fore, Style
from datetime import datetime
import os

colorama.init()

class Logger:
    def __init__(self, name: str = "WagnerBot"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # Создаем папку для логов если ее нет
        if not os.path.exists('logs'):
            os.makedirs('logs')

        # Файловый обработчик
        file_handler = logging.FileHandler('logs/bot.log', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)

        # Консольный обработчик
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(message)s')
        console_handler.setFormatter(console_formatter)

        # Добавляем обработчики
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def _get_color(self, level: str):
        """Возвращает цвет для уровня логирования"""
        colors = {
            'INFO': Fore.CYAN,
            'WARNING': Fore.YELLOW,
            'ERROR': Fore.RED,
            'CRITICAL': Fore.RED + Style.BRIGHT,
            'SUCCESS': Fore.GREEN,
            'DEBUG': Fore.MAGENTA
        }
        return colors.get(level, Fore.WHITE)

    def log(self, level: str, message: str):
        """Основной метод логирования"""
        color = self._get_color(level)
        timestamp = datetime.now().strftime('%H:%M:%S')

        # Для файла
        self.logger.log(getattr(logging, level), message)

        # Для консоли с цветом
        if level in ['SUCCESS']:
            level = 'INFO'
        console_message = f"{Fore.WHITE}[{timestamp}] {color}[{level}] {Fore.RESET}{message}"
        print(console_message)

    def info(self, message: str):
        self.log('INFO', message)

    def warning(self, message: str):
        self.log('WARNING', message)

    def error(self, message: str):
        self.log('ERROR', message)

    def critical(self, message: str):
        self.log('CRITICAL', message)

    def success(self, message: str):
        self.log('SUCCESS', message)

    def debug(self, message: str):
        self.log('DEBUG', message)

    def command(self, user: str, command: str, guild: str = None):
        """Логирование команд"""
        if guild:
            message = f"{user} использовал команду {command} на сервере {guild}"
        else:
            message = f"{user} использовал команду {command}"
        self.info(message)

    def application_event(self, event: str, user: str, app_id: int = None, reviewer: str = None):
        """Логирование событий заявок"""
        if app_id and reviewer:
            message = f"{event} | Заявка #{app_id} | Пользователь: {user} | Админ: {reviewer}"
        elif app_id:
            message = f"{event} | Заявка #{app_id} | Пользователь: {user}"
        else:
            message = f"{event} | Пользователь: {user}"
        self.info(message)

# Создаем глобальный логгер
logger = Logger()
