import discord
from discord.ext import commands
import os
import sys
import asyncio

# Добавляем корень проекта в sys.path для корректного импорта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Импортируем конфиг
from config import config

# Импортируем остальные модули
from database.database import Database
from utils.logger import logger

# Инициализация бота
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

class WagnerBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix=config.PREFIX,
            intents=intents,
            help_command=None
        )

        # Инициализация компонентов с использованием конфига
        self.db = Database(db_path=config.DB_PATH)
        self.logger = logger
        self.config = config

        self.log_channel = None

    async def setup_hook(self):
        """Настройка бота при запуске"""
        # Загружаем коги
        await self.load_cogs()

        # Синхронизируем команды
        await self.tree.sync()

        self.logger.success("✅ Бот успешно настроен!")

    async def load_cogs(self):
        """Загружает все модули (cogs)"""
        # Импортируем и регистрируем коги
        from cogs.admin import AdminCog
        from cogs.stats import StatsCog

        try:
            # Передаем конфиг в коги
            await self.add_cog(AdminCog(self, self.db, self.logger, self.config))
            await self.add_cog(StatsCog(self, self.db, self.logger, self.config))
            self.logger.success("✅ Все модули загружены!")
        except Exception as e:
            self.logger.error(f"❌ Ошибка загрузки модулей: {str(e)}")
            raise

    async def on_ready(self):
        """Событие при запуске бота"""
        self.logger.success(f"✅ Бот {self.user} успешно запущен!")
        self.logger.info(f"📊 Серверов: {len(self.guilds)}")

        # Устанавливаем канал для логов
        if self.config.LOG_CHANNEL_ID:
            for guild in self.guilds:
                self.log_channel = guild.get_channel(self.config.LOG_CHANNEL_ID)
                if self.log_channel:
                    break

        if self.log_channel:
            self.logger.info(f"📝 Канал логов: #{self.log_channel.name}")
        else:
            self.logger.warning("⚠️ Канал логов не найден!")

        # Устанавливаем статус бота
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"заявки семьи {self.config.FAMILY_NAME} 👑"
            ),
            status=discord.Status.online
        )

        self.logger.success("🎮 Бот готов к работе!")

    async def on_application_command(self, ctx):
        """Логирование использования команд"""
        self.logger.command(str(ctx.user), ctx.command.name, ctx.guild.name if ctx.guild else "DM")

        # Также логируем в БД
        self.db.add_log(
            action=f"command_{ctx.command.name}",
            user=ctx.user
        )

# Создаем экземпляр бота
bot = WagnerBot()

# Команда помощи (теперь как hybrid_command)
@bot.hybrid_command(name="помощь", description="Показывает все команды бота")
async def помощь(ctx):
    embed = discord.Embed(
        title=f"🛠️ КОМАНДЫ БОТА {config.FAMILY_NAME}",
        description="Полный список доступных команд",
        color=config.EMBED_COLOR
    )

    # Админ команды
    embed.add_field(
        name="👑 **АДМИНИСТРАТОРЫ**",
        value=(
            f"`/набор [канал]` - Открыть набор в семью\n"
            f"`/закрыть_набор [канал]` - Закрыть набор\n"
            f"`/очистить_заявки` - Удалить все ожидающие заявки\n"
            f"`/найти_заявку [поиск]` - Найти заявку\n"
        ),
        inline=False
    )

    # Статистика
    embed.add_field(
        name="📊 **СТАТИСТИКА**",
        value=(
            f"`/статистика` - Показать статистику заявок\n"
            f"`/логи [количество]` - Показать последние логи\n"
            f"`/мои_заявки` - Показать ваши заявки\n"
        ),
        inline=False
    )

    # Информация
    embed.add_field(
        name="ℹ️ **ИНФОРМАЦИЯ**",
        value=(
            f"`/помощь` - Показать это сообщение\n"
        ),
        inline=False
    )

    embed.set_footer(text=config.EMBED_FOOTER_TEXT)

    await ctx.send(embed=embed, ephemeral=True)

# Запуск бота
if __name__ == "__main__":
    logger.info(f"🚀 Запуск бота семьи {config.FAMILY_NAME}...")

    try:
        bot.run(config.BOT_TOKEN)
    except discord.LoginFailure:
        logger.critical("❌ Неверный токен бота! Проверьте .env файл")
    except Exception as e:
        logger.critical(f"❌ Критическая ошибка при запуске: {str(e)}")
        import traceback
        logger.critical(traceback.format_exc())
