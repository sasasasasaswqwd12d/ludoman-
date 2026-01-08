import discord
from discord.ext import commands
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import config
from database.database import Database
from utils.logger import logger
from utils.views import ApplicationReviewView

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

        self.db = Database(db_path=config.DB_PATH)
        self.logger = logger
        self.config = config

        self.log_channel = None

    async def setup_hook(self):
        await self.load_cogs()
        await self.tree.sync()
        self.logger.success("✅ Бот настроен!")

    async def load_cogs(self):
        from cogs.admin import AdminCog
        from cogs.stats import StatsCog

        try:
            await self.add_cog(AdminCog(self, self.db, self.logger, self.config))
            await self.add_cog(StatsCog(self, self.db, self.logger, self.config))
            self.logger.success("✅ Модули загружены!")
        except Exception as e:
            self.logger.error(f"❌ Ошибка загрузки модулей: {str(e)}")

    async def on_ready(self):
        self.logger.success(f"✅ Бот {self.user} запущен!")
        self.logger.info(f"📊 Серверов: {len(self.guilds)}")

        if self.config.LOG_CHANNEL_ID:
            for guild in self.guilds:
                self.log_channel = guild.get_channel(self.config.LOG_CHANNEL_ID)
                if self.log_channel:
                    break

        if self.log_channel:
            self.logger.info(f"📝 Канал логов: #{self.log_channel.name}")
        else:
            self.logger.warning("⚠️ Канал логов не найден!")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"заявки семьи {self.config.FAMILY_NAME} 👑"
            ),
            status=discord.Status.online
        )

        self.logger.success("🎮 Бот готов!")

    async def on_application_command(self, ctx):
        self.logger.command(str(ctx.user), ctx.command.name, ctx.guild.name if ctx.guild else "DM")
        self.db.add_log(
            action=f"command_{ctx.command.name}",
            user=ctx.user
        )

bot = WagnerBot()

@bot.hybrid_command(name="помощь", description="Показывает все команды бота")
async def помощь(ctx):
    embed = discord.Embed(
        title=f"🛠️ КОМАНДЫ БОТА {config.FAMILY_NAME}",
        description="Полный список команд",
        color=config.EMBED_COLOR
    )

    embed.add_field(
        name="👑 **АДМИНИСТРАТОРЫ**",
        value=(
            "`/набор [канал]` - Открыть набор в семью\n"
            "`/закрыть_набор [канал]` - Закрыть набор\n"
            "`/найти_заявку [поиск]` - Найти заявку"
        ),
        inline=False
    )

    embed.add_field(
        name="📊 **СТАТИСТИКА**",
        value=(
            "`/статистика` - Показать статистику\n"
            "`/логи [количество]` - Показать логи\n"
            "`/мои_заявки` - Мои заявки"
        ),
        inline=False
    )

    embed.add_field(
        name="ℹ️ **ИНФОРМАЦИЯ**",
        value="`/помощь` - Показать это сообщение",
        inline=False
    )

    embed.set_footer(text=config.EMBED_FOOTER_TEXT)
    await ctx.send(embed=embed, ephemeral=True)

if __name__ == "__main__":
    logger.info(f"🚀 Запуск бота семьи {config.FAMILY_NAME}...")

    try:
        bot.run(config.BOT_TOKEN)
    except discord.LoginFailure:
        logger.critical("❌ Неверный токен бота!")
    except Exception as e:
        logger.critical(f"❌ Ошибка: {str(e)}")
