import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Конфигурация
TOKEN = os.getenv('BOT_TOKEN')
if not TOKEN:
    print("❌ Не указан BOT_TOKEN в .env файле!")
    exit(1)

ADMIN_ROLE = 1458801623047340062
REVIEW_ROLES = [1458801623047340062, 1458801592215142485]
MEMBER_ROLE_1 = 1458801407418171537
MEMBER_ROLE_2 = 1458802152058126437

# Инициализация бота
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='/', intents=intents, help_command=None)

@bot.event
async def on_ready():
    print(f'✅ Бот {bot.user} успешно запущен!')
    print(f'📊 Серверов: {len(bot.guilds)}')

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="заявки семьи WAGNER 👑"
        ),
        status=discord.Status.online
    )

    print('🎮 Бот готов к работе!')

@bot.hybrid_command(name="тест", description="Тестовая команда")
async def тест(ctx):
    """Простая тестовая команда"""
    embed = discord.Embed(
        title="✅ Тест",
        description="Бот работает корректно!",
        color=0x8B0000
    )
    await ctx.send(embed=embed)

@bot.hybrid_command(name="помощь", description="Показывает команды бота")
async def помощь(ctx):
    embed = discord.Embed(
        title="🛠️ КОМАНДЫ БОТА WAGNER",
        description="Бот системы набора в семью WAGNER",
        color=0x8B0000
    )

    embed.add_field(
        name="Основные команды",
        value="`/тест` - Проверка работы бота\n`/помощь` - Показать это сообщение",
        inline=False
    )

    await ctx.send(embed=embed, ephemeral=True)

# Запуск бота
if __name__ == "__main__":
    print("🚀 Запуск бота семьи WAGNER...")

    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print("❌ Неверный токен бота! Проверьте .env файл")
    except Exception as e:
        print(f"❌ Ошибка при запуске: {str(e)}")
