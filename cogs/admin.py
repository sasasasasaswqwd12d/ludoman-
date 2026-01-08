import discord
from discord.ext import commands
from discord import app_commands
import datetime

class AdminCog(commands.Cog):
    def __init__(self, bot, db, logger, config):
        self.bot = bot
        self.db = db
        self.logger = logger
        self.config = config

    # Декоратор проверки ролей без параметров
    def has_admin_role():
        """Кастомный декоратор для проверки роли администратора"""
        async def predicate(interaction: discord.Interaction):
            # Импортируем config здесь
            from config import config as cfg
            user_roles = [role.id for role in interaction.user.roles]
            return cfg.ADMIN_ROLE in user_roles
        return app_commands.check(predicate)

    @app_commands.command(name="набор", description="Открыть набор в семью WAGNER")
    @has_admin_role()
    async def открыть_набор(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Открывает набор в семью"""
        try:
            from utils.views import ApplicationView

            embed = discord.Embed(
                title=f"🎯 СЕМЬЯ {self.config.FAMILY_NAME} ОТКРЫВАЕТ НАБОР!",
                description=self.config.FAMILY_DESCRIPTION + "\n\n**📝 Для подачи заявки нажмите кнопку ниже!**",
                color=self.config.EMBED_COLOR,
                timestamp=datetime.datetime.now()
            )

            if self.config.EMBED_THUMBNAIL_URL:
                embed.set_thumbnail(url=self.config.EMBED_THUMBNAIL_URL)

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
        """Обработка ошибок для команды набор"""
        if isinstance(error, app_commands.CheckFailure):
            embed = discord.Embed(
                title="❌ Доступ запрещен",
                description="У вас нет прав для использования этой команды!",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(
                title="❌ Ошибка",
                description=f"Произошла ошибка: {str(error)}",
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
                details=f"Канал: {канал.mention}, удалено сообщений: {len(messages)}"
            )

            embed = discord.Embed(
                title="✅ Набор закрыт!",
                description=f"Удалено {len(messages)} сообщений с набором из канала {канал.mention}",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Ошибка при закрытии набора: {str(e)}")
            await interaction.response.send_message(f"❌ Ошибка: {str(e)}", ephemeral=True)

    @app_commands.command(name="очистить_заявки", description="Очистить все ожидающие заявки")
    @has_admin_role()
    async def очистить_заявки(self, interaction: discord.Interaction):
        """Очищает все ожидающие заявки"""
        try:
            pending = self.db.get_pending_applications()

            if not pending:
                await interaction.response.send_message("✅ Нет ожидающих заявок для очистки!", ephemeral=True)
                return

            # Создаем embed для подтверждения
            embed = discord.Embed(
                title="⚠️ ПОДТВЕРЖДЕНИЕ ОЧИСТКИ",
                description=f"Вы собираетесь удалить {len(pending)} ожидающих заявок!\n\n**Это действие нельзя отменить!**",
                color=discord.Color.orange()
            )

            # Создаем кнопки подтверждения
            class ConfirmView(discord.ui.View):
                def __init__(self, db, logger, original_interaction):
                    super().__init__(timeout=30)
                    self.db = db
                    self.logger = logger
                    self.original_interaction = original_interaction
                    self.confirmed = False

                @discord.ui.button(label="✅ Подтвердить", style=discord.ButtonStyle.danger)
                async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
                    if interaction.user != self.original_interaction.user:
                        await interaction.response.send_message("❌ Вы не можете подтвердить это действие!", ephemeral=True)
                        return

                    self.confirmed = True
                    button.disabled = True
                    button.label = "⏳ Удаление..."

                    await interaction.response.edit_message(view=self)

                    # Удаляем заявки
                    deleted_count = 0
                    for app in pending:
                        try:
                            self.db.delete_application(app.id)
                            deleted_count += 1
                        except:
                            pass

                    # Логируем
                    self.logger.application_event(
                        "Очистка заявок",
                        str(self.original_interaction.user),
                        None,
                        str(interaction.user)
                    )
                    self.db.add_log(
                        action="applications_cleared",
                        user=interaction.user,
                        details=f"Удалено заявок: {deleted_count}"
                    )

                    embed = discord.Embed(
                        title="✅ ЗАЯВКИ ОЧИЩЕНЫ",
                        description=f"Удалено {deleted_count} ожидающих заявок",
                        color=discord.Color.green()
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    self.stop()

                @discord.ui.button(label="❌ Отмена", style=discord.ButtonStyle.secondary)
                async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
                    if interaction.user != self.original_interaction.user:
                        await interaction.response.send_message("❌ Вы не можете отменить это действие!", ephemeral=True)
                        return

                    embed = discord.Embed(
                        title="❌ ОТМЕНЕНО",
                        description="Очистка заявок отменена",
                        color=discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    self.stop()

            view = ConfirmView(self.db, self.logger, interaction)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Ошибка при очистке заявок: {str(e)}")
            await interaction.response.send_message(f"❌ Ошибка: {str(e)}", ephemeral=True)

    @app_commands.command(name="найти_заявку", description="Найти заявку по ID или пользователю")
    @has_admin_role()
    async def найти_заявку(self, interaction: discord.Interaction, поиск: str):
        """Ищет заявку по различным параметрам"""
        try:
            # Пытаемся найти по ID заявки
            if поиск.isdigit() and len(поиск) <= 8:
                app = self.db.get_application(int(поиск))
                if app:
                    await self.show_application(interaction, app)
                    return

            # Пытаемся найти по ID пользователя
            if поиск.isdigit():
                try:
                    user = await self.bot.fetch_user(int(поиск))
                    if user:
                        apps = self.db.get_user_applications(user.id)
                        if apps:
                            await self.show_user_applications(interaction, user, apps)
                            return
                except:
                    pass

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
        embed.add_field(name="🔄 Обновлена", value=app.updated_at.strftime('%d.%m.%Y %H:%M'), inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def show_user_applications(self, interaction: discord.Interaction, user, apps):
        """Показывает все заявки пользователя"""
        embed = discord.Embed(
            title=f"📋 ЗАЯВКИ ПОЛЬЗОВАТЕЛЯ {user.name}",
            description=f"Всего заявок: {len(apps)}",
            color=discord.Color.blue()
        )

        for app in apps[:3]:  # Показываем 3 последние заявки
            status_emoji = {
                'pending': '⏳',
                'called': '📞',
                'approved': '✅',
                'rejected': '❌'
            }.get(app.status, '❓')

            embed.add_field(
                name=f"{status_emoji} Заявка #{app.id}",
                value=(
                    f"**Статус:** {app.status}\n"
                    f"**Ник:** {app.nickname}\n"
                    f"**Возраст:** {app.age}\n"
                    f"**Подана:** {app.created_at.strftime('%d.%m.%Y %H:%M')}"
                ),
                inline=False
            )

        if len(apps) > 3:
            embed.set_footer(text=f"Показано 3 из {len(apps)} заявок")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    def get_status_color(self, status):
        """Возвращает цвет для статуса"""
        colors = {
            'pending': discord.Color.orange(),
            'called': discord.Color.gold(),
            'approved': discord.Color.green(),
            'rejected': discord.Color.red()
        }
        return colors.get(status, discord.Color.default())

async def setup(bot):
    """Функция для загрузки кога"""
    from config import config
    await bot.add_cog(AdminCog(bot, bot.db, bot.logger, config))
