import discord
from discord.ext import commands
from discord import app_commands
import datetime
import io

class StatsCog(commands.Cog):
    def __init__(self, bot, db, logger, config):
        self.bot = bot
        self.db = db
        self.logger = logger
        self.config = config

    def has_review_role():
        """Кастомный декоратор для проверки ролей ревьювера"""
        async def predicate(interaction: discord.Interaction):
            from config import config as cfg
            user_roles = [role.id for role in interaction.user.roles]
            return any(role_id in cfg.REVIEW_ROLES for role_id in user_roles)
        return app_commands.check(predicate)

    @app_commands.command(name="статистика", description="Статистика заявок семьи WAGNER")
    @has_review_role()
    async def stats(self, interaction: discord.Interaction):
        """Показывает статистику заявок"""
        stats_data = self.db.get_stats()

        embed = discord.Embed(
            title=f"📊 СТАТИСТИКА ЗАЯВОК {self.config.FAMILY_NAME}",
            description="Аналитика работы системы набора в семью",
            color=discord.Color.dark_purple(),
            timestamp=datetime.datetime.now()
        )

        # Основная статистика
        embed.add_field(
            name="📈 Общая статистика",
            value=(
                f"• **Всего заявок:** {stats_data['total_applications']}\n"
                f"• **Одобрено:** {stats_data['approved_applications']}\n"
                f"• **Отклонено:** {stats_data['rejected_applications']}\n"
                f"• **В ожидании:** {stats_data['pending_applications']}\n"
                f"• **Процент одобрения:** {stats_data['approval_rate']:.1f}%"
            ),
            inline=False
        )

        # Временная статистика
        embed.add_field(
            name="🕐 Активность",
            value=(
                f"• **Сегодня:** {stats_data['today_applications']} заявок\n"
                f"• **За неделю:** {stats_data['week_applications']} заявок\n"
                f"• **Среднее время обработки:** {stats_data['average_processing_time']*24:.1f} часов"
            ),
            inline=False
        )

        # Визуализация статистики с помощью ASCII графика
        if stats_data['total_applications'] > 0:
            chart_text = self.generate_ascii_chart(stats_data)
            embed.add_field(
                name="📊 Визуализация",
                value=f"```{chart_text}```",
                inline=False
            )

        # Самые активные дни
        weekly_stats = self.db.get_weekly_stats()
        if weekly_stats:
            embed.add_field(
                name="📅 Активность по дням",
                value=self.format_weekly_stats(weekly_stats),
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    def generate_ascii_chart(self, stats_data):
        """Генерирует ASCII график статистики"""
        total = stats_data['total_applications']
        if total == 0:
            return "Нет данных для графика"

        approved = stats_data['approved_applications']
        rejected = stats_data['rejected_applications']
        pending = stats_data['pending_applications']

        # Проценты
        approved_pct = (approved / total * 100) if total > 0 else 0
        rejected_pct = (rejected / total * 100) if total > 0 else 0
        pending_pct = (pending / total * 100) if total > 0 else 0

        # Создаем ASCII бар
        bar_length = 20

        approved_bar = "█" * int(approved_pct * bar_length / 100)
        rejected_bar = "█" * int(rejected_pct * bar_length / 100)
        pending_bar = "█" * int(pending_pct * bar_length / 100)

        chart = f"✅ Одобрены: {approved_bar} {approved_pct:.1f}% ({approved})\n"
        chart += f"❌ Отклонены: {rejected_bar} {rejected_pct:.1f}% ({rejected})\n"
        chart += f"⏳ В ожидании: {pending_bar} {pending_pct:.1f}% ({pending})"

        return chart

    def format_weekly_stats(self, weekly_stats):
        """Форматирует статистику по дням недели"""
        days_map = {
            0: "Понедельник",
            1: "Вторник",
            2: "Среда",
            3: "Четверг",
            4: "Пятница",
            5: "Суббота",
            6: "Воскресенье"
        }

        text = ""
        for day_num, count in weekly_stats.items():
            day_name = days_map.get(day_num, f"День {day_num}")
            text += f"• **{day_name}:** {count} заявок\n"

        return text

    @app_commands.command(name="логи", description="Показывает последние действия")
    @has_review_role()
    async def show_logs(self, interaction: discord.Interaction, количество: app_commands.Range[int, 1, 50] = 10):
        """Показывает последние записи логов"""
        logs = self.db.get_logs(limit=количество)

        if not logs:
            await interaction.response.send_message("📭 Логов пока нет!", ephemeral=True)
            return

        embed = discord.Embed(
            title="📝 ПОСЛЕДНИЕ ДЕЙСТВИЯ",
            description=f"Последние {len(logs)} записей из логов",
            color=discord.Color.dark_grey()
        )

        for log in logs:
            action_emoji = {
                'application_submitted': '📄',
                'application_called': '📞',
                'application_approved': '✅',
                'application_rejected': '❌',
                'набор_opened': '🎯',
                'набор_closed': '🚫'
            }.get(log.action, '📝')

            value = f"**Действие:** {action_emoji} {log.action}\n"
            value += f"**Пользователь:** {log.user_name}\n"
            if log.target_name:
                value += f"**Цель:** {log.target_name}\n"
            if log.details:
                value += f"**Детали:** {log.details[:100]}...\n" if len(log.details) > 100 else f"**Детали:** {log.details}\n"
            value += f"**Время:** {log.created_at.strftime('%d.%m.%Y %H:%M')}"

            embed.add_field(
                name=f"#{log.id}",
                value=value,
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="мои_заявки", description="Показывает ваши заявки")
    async def my_applications(self, interaction: discord.Interaction):
        """Показывает заявки пользователя"""
        applications = self.db.get_user_applications(interaction.user.id)

        if not applications:
            embed = discord.Embed(
                title="📭 У вас нет заявок",
                description="Вы еще не подавали заявок в семью WAGNER",
                color=discord.Color.blue()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title=f"📋 ВАШИ ЗАЯВКИ ({len(applications)})",
            description="История ваших заявок в семью WAGNER",
            color=discord.Color.blue()
        )

        for app in applications[:5]:  # Показываем последние 5 заявок
            status_emoji = {
                'pending': '⏳',
                'called': '📞',
                'approved': '✅',
                'rejected': '❌'
            }.get(app.status, '❓')

            status_text = {
                'pending': 'В ожидании',
                'called': 'Вызван на обзвон',
                'approved': 'Одобрено',
                'rejected': 'Отклонено'
            }.get(app.status, 'Неизвестно')

            embed.add_field(
                name=f"{status_emoji} Заявка #{app.id}",
                value=(
                    f"**Статус:** {status_text}\n"
                    f"**Ник в игре:** {app.nickname}\n"
                    f"**Возраст:** {app.age}\n"
                    f"**Подана:** {app.created_at.strftime('%d.%m.%Y %H:%M')}\n"
                    f"**Обновлена:** {app.updated_at.strftime('%d.%m.%Y %H:%M')}"
                ),
                inline=False
            )

        if len(applications) > 5:
            embed.set_footer(text=f"Показано 5 из {len(applications)} заявок")

        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Функция для загрузки кога"""
    from config import config
    await bot.add_cog(StatsCog(bot, bot.db, bot.logger, config))
