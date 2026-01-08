import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

class Config:
    # ========== ОБЯЗАТЕЛЬНЫЕ НАСТРОЙКИ ==========
    # Токен бота (из .env файла)
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    if not BOT_TOKEN:
        raise ValueError("❌ BOT_TOKEN не найден в .env файле!")

    # ========== ID РОЛЕЙ СЕРВЕРА ==========
    # Роль для команды /набор
    ADMIN_ROLE = 1458801623047340062

    # Роли для проверки заявок (кнопки одобрения/отказа/вызова)
    REVIEW_ROLES = [1458801623047340062, 1458801592215142485]

    # Роли которые выдаются при принятии в семью
    MEMBER_ROLE_1 = 1458801407418171537
    MEMBER_ROLE_2 = 1458802152058126437

    # ========== ID КАНАЛОВ ==========
    # Канал для логов (опционально, можно указать в .env)
    LOG_CHANNEL_ID = int(os.getenv('LOG_CHANNEL_ID', 0))

    # ========== НАСТРОЙКИ БАЗЫ ДАННЫХ ==========
    DB_PATH = "data/wagner_bot.db"

    # ========== НАСТРОЙКИ ЛОГИРОВАНИЯ ==========
    LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_FILE = "logs/bot.log"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

    # ========== НАСТРОЙКИ БОТА ==========
    # Префикс команд (для текстовых команд)
    PREFIX = "/"

    # Цвет embed сообщений (HEX)
    EMBED_COLOR = 0x8B0000  # Темно-красный

    # Таймауты (в секундах)
    BUTTON_TIMEOUT = None  # None = кнопки работают вечно
    MODAL_TIMEOUT = 300    # 5 минут для заполнения формы

    # ========== НАСТРОЙКИ ЗАЯВОК ==========
    # Минимальный возраст для подачи заявки
    MIN_AGE = 14

    # Максимальное количество заявок от одного пользователя
    MAX_APPLICATIONS_PER_USER = 3

    # Время через которое можно подать новую заявку после отказа (в днях)
    REAPPLY_AFTER_REJECTION_DAYS = 14

    # Автоудаление старых заявок (в днях)
    AUTO_DELETE_OLD_APPLICATIONS_DAYS = 30

    # ========== ТЕКСТЫ И СООБЩЕНИЯ ==========
    # Название семьи
    FAMILY_NAME = "WAGNER"

    # Описание семьи для embed
    FAMILY_DESCRIPTION = (
        "✨ Присоединяйся к нашей большой семье в GTA5 RP!\n\n"
        "📋 **Критерии для вступления:**\n"
        "🎂 **Возраст:** от 14 лет\n"
        "🧠 **Адекватность:** обязательна\n"
        "🎤 **Рабочий микрофон:** обязательно\n"
        "👥 **Командный дух:** готовность работать в команде\n"
        "⏰ **Активность:** регулярное участие в жизни семьи\n\n"
        "🎮 **Что мы предлагаем:**\n"
        "💼 Развитую структуру семьи\n"
        "👥 Поддержку опытных игроков\n"
        "🏆 Участие в ивентах и мероприятиях\n"
        "🤝 Дружескую атмосферу"
    )

    # URL картинок для embed
    EMBED_THUMBNAIL_URL = "https://i.imgur.com/XfRl0Gb.png"  # Замените на свою
    EMBED_FOOTER_TEXT = "Семья WAGNER | GTA5 RP"

    # ========== НАСТРОЙКИ СТАТИСТИКИ ==========
    # Включить генерацию графиков
    ENABLE_CHARTS = True

    # Размер графика
    CHART_WIDTH = 8
    CHART_HEIGHT = 6
    CHART_DPI = 100

    # Цвета для графиков
    CHART_COLORS = ['#2ecc71', '#e74c3c', '#f39c12', '#3498db']

    # ========== ПУТИ К ФАЙЛАМ ==========
    @staticmethod
    def ensure_directories():
        """Создает необходимые директории если они не существуют"""
        directories = ['data', 'logs', 'database', 'utils', 'cogs']
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)
                print(f"✅ Создана директория: {directory}")

    # ========== ПРОВЕРКА НАСТРОЕК ==========
    @classmethod
    def validate_config(cls):
        """Проверяет корректность конфигурации"""
        errors = []

        # Проверка токена
        if not cls.BOT_TOKEN or cls.BOT_TOKEN == "ваш_токен_бота_здесь":
            errors.append("❌ Не указан BOT_TOKEN в .env файле")

        # Проверка ID ролей
        role_ids = [
            cls.ADMIN_ROLE,
            *cls.REVIEW_ROLES,
            cls.MEMBER_ROLE_1,
            cls.MEMBER_ROLE_2
        ]

        for role_id in role_ids:
            if not isinstance(role_id, int) or role_id <= 0:
                errors.append(f"❌ Некорректный ID роли: {role_id}")

        # Проверка минимального возраста
        if cls.MIN_AGE < 14 or cls.MIN_AGE > 100:
            errors.append(f"❌ Некорректный минимальный возраст: {cls.MIN_AGE}")

        # Проверка путей
        if not cls.DB_PATH.endswith('.db'):
            errors.append(f"❌ Некорректный путь к БД: {cls.DB_PATH}")

        if errors:
            error_message = "\n".join(errors)
            raise ValueError(f"Ошибки в конфигурации:\n{error_message}")

        print("✅ Конфигурация загружена успешно!")
        return True

# Создаем экземпляр конфига
config = Config()

# Создаем директории при импорте
config.ensure_directories()

# Проверяем конфигурацию
try:
    config.validate_config()
except ValueError as e:
    print(e)
    exit(1)
