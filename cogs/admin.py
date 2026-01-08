import discord
from discord.ext import commands
from discord import app_commands
import datetime
from utils.views import ApplicationView

class AdminCog(commands.Cog):
    def __init__(self, bot, db, logger, config):
        self.bot = bot
        self.db = db
        self.logger = logger
        self.config = config

    def has_admin_role():
        async def predicate(interaction: discord.Interaction):
            from config import config as cfg
            user_roles = [role.id for role in interaction.user.roles]
            return cfg.ADMIN_ROLE in user_roles
        return app_commands.check(predicate)

    @app_commands.command(name="набор", description="Открыть набор в семью WAGNER")
    @has_admin_role()
    async def открыть_набор(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Открывает набор в семью"""
        try:
            embed = discord.Embed(
                title=f"🎯 СЕМЬЯ {self.config.FAMILY_NAME} ОТКРЫВАЕТ НАБОР!",
                description=self.config.FAMILY_DESCRIPTION + "\n\n**📝 Для подачи заявки нажмите кнопку ниже!**",
                color=self.config.EMBED_COLOR,
                timestamp=datetime.datetime.now()
            )
            embed.set_footer(text=self.config.EMBED_FOOTER_TEXT)

            view = ApplicationView(self.db, self.logger, self.config)

            await канал.send(embed=embed, view=view)

            # Логируем
            self.logger.command(str(interaction.user), "/набор", interaction.guild.name)
            self.db.add_log(
                action="набор_opened",
                user=interaction.user,
                details=f"Канал: {канал.mention}"
            )

            embed_success = discord.Embed(
                title="✅ Набор открыт!",
                description=f"Сообщение с набором отправлено в канал {канал.mention}",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed_success, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Ошибка при открытии набора: {str(e)}")
            await interaction.response.send_message(f"❌ Ошибка: {str(e)}", ephemeral=True)

    @открыть_набор.error
    async def открыть_набор_error(self, interaction: discord.Interaction, error):
        if isinstance(error, app_commands.CheckFailure):
            embed = discord.Embed(
                title="❌ Доступ запрещен",
                description="У вас нет прав для использования этой команды!",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="закрыть_набор", description="Закрыть все наборы в канале")
    @has_admin_role()
    async def закрыть_набор(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Закрывает набор в указанном канале"""
        try:
            messages = []
            async for message in канал.history(limit=50):
                if message.author == self.bot.user and message.embeds:
                    if "ОТКРЫВАЕТ НАБОР" in message.embeds[0].title:
                        await message.delete()
                        messages.append(message.id)

            self.db.add_log(
                action="набор_closed",
                user=interaction.user,
                details=f"Удалено сообщений: {len(messages)}"
            )

            embed = discord.Embed(
                title="✅ Набор закрыт!",
                description=f"Удалено {len(messages)} сообщений с набором",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Ошибка при закрытии набора: {str(e)}")
            await interaction.response.send_message(f"❌ Ошибка: {str(e)}", ephemeral=True)

    @app_commands.command(name="найти_заявку", description="Найти заявку по ID или пользователю")
    @has_admin_role()
    async def найти_заявку(self, interaction: discord.Interaction, поиск: str):
        """Ищет заявку по различным параметрам"""
        try:
            # По ID заявки
            if поиск.isdigit() and len(поиск) <= 8:
                app = self.db.get_application(int(поиск))
                if app:
                    await self.show_application(interaction, app)
                    return

            embed = discord.Embed(
                title="❌ Заявка не найдена",
                description=f"Не удалось найти заявку по запросу: `{поиск}`",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Ошибка при поиске заявки: {str(e)}")
            await interaction.response.send_message(f"❌ Ошибка: {str(e)}", ephemeral=True)

    async def show_application(self, interaction: discord.Interaction, app):
        """Показывает информацию о заявке"""
        embed = discord.Embed(
            title=f"📋 ЗАЯВКА #{app.id}",
            color=self.get_status_color(app.status),
            timestamp=app.created_at
        )

        status_text = {
            'pending': '⏳ В ожидании',
            'called': '📞 Вызван на обзвон',
            'approved': '✅ Одобрено',
            'rejected': '❌ Отклонено'
        }.get(app.status, '❓ Неизвестно')

        embed.add_field(name="👤 Пользователь", value=f"{app.user_name} (ID: {app.user_id})", inline=False)
        embed.add_field(name="🎮 Игровой ник", value=app.nickname, inline=True)
        embed.add_field(name="🎂 Возраст", value=str(app.age), inline=True)
        embed.add_field(name="📛 Настоящее имя", value=app.real_name, inline=True)
        embed.add_field(name="📍 Откуда узнал", value=app.source, inline=False)
        embed.add_field(name="📊 Статус", value=status_text, inline=False)

        if app.reviewer_name:
            embed.add_field(name="👑 Администратор", value=app.reviewer_name, inline=True)

        if app.reason:
            embed.add_field(name="📋 Причина", value=app.reason[:200] + "..." if len(app.reason) > 200 else app.reason, inline=False)

        embed.add_field(name="📅 Подана", value=app.created_at.strftime('%d.%m.%Y %H:%M'), inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    def get_status_color(self, status):
        colors = {
            'pending': discord.Color.orange(),
            'called': discord.Color.gold(),
            'approved': discord.Color.green(),
            'rejected': discord.Color.red()
        }
        return colors.get(status, discord.Color.default())

async def setup(bot):
    from config import config
    await bot.add_cog(AdminCog(bot, bot.db, bot.logger, config))
