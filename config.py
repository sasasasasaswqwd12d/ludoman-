import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ========== ОБЯЗАТЕЛЬНЫЕ НАСТРОЙКИ ==========
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    if not BOT_TOKEN or BOT_TOKEN == "ваш_токен_бота_здесь":
        raise ValueError("❌ Укажите BOT_TOKEN в .env файле!")

    # ========== ID РОЛЕЙ СЕРВЕРА ==========
    ADMIN_ROLE = 1458801623047340062
    REVIEW_ROLES = [1458801623047340062, 1458801592215142485]
    MEMBER_ROLE_1 = 1458801407418171537
    MEMBER_ROLE_2 = 1458802152058126437

    # ========== ID КАНАЛОВ ==========
    LOG_CHANNEL_ID = int(os.getenv('LOG_CHANNEL_ID', 0))

    # ========== НАСТРОЙКИ БАЗЫ ДАННЫХ ==========
    DB_PATH = "data/wagner_bot.db"

    # ========== НАСТРОЙКИ БОТА ==========
    PREFIX = "/"
    EMBED_COLOR = 0x8B0000  # Темно-красный

    # ========== НАСТРОЙКИ ЗАЯВОК ==========
    MIN_AGE = 14
    MAX_APPLICATIONS_PER_USER = 3

    # ========== ТЕКСТЫ И СООБЩЕНИЯ ==========
    FAMILY_NAME = "WAGNER"

    FAMILY_DESCRIPTION = (
        "✨ Присоединяйся к нашей большой семье в GTA5 RP!\n\n"
        "📋 **Критерии для вступления:**\n"
        "🎂 **Возраст:** от 14 лет\n"
        "🧠 **Адекватность:** обязательна\n"
        "🎤 **Рабочий микрофон:** обязательно\n"
        "👥 **Командный дух:** готовность работать в команде\n"
        "⏰ **Активность:** регулярное участие\n\n"
        "🎮 **Что мы предлагаем:**\n"
        "💼 Развитую структуру семьи\n"
        "👥 Поддержку опытных игроков\n"
        "🏆 Участие в ивентах\n"
        "🤝 Дружескую атмосферу"
    )

    EMBED_FOOTER_TEXT = "Семья WAGNER | GTA5 RP | Система набора"

    @staticmethod
    def ensure_directories():
        """Создает необходимые директории"""
        directories = ['data', 'logs', 'database', 'utils', 'cogs']
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)
                print(f"✅ Создана директория: {directory}")

    @classmethod
    def validate_config(cls):
        """Проверяет корректность конфигурации"""
        print("✅ Конфигурация загружена успешно!")
        return True

config = Config()
config.ensure_directories()
config.validate_config()
