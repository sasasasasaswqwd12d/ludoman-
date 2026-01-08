import discord
from discord.ui import Button, View, Modal, TextInput
import datetime

class ApplicationModal(Modal):
    def __init__(self, db, logger, config):
        super().__init__(title=f"📝 Заявка в семью {config.FAMILY_NAME}")
        self.db = db
        self.logger = logger
        self.config = config

        self.nickname = TextInput(
            label="1. Ваш ник на сервере",
            placeholder="Введите ваш игровой никнейм",
            required=True,
            max_length=32
        )

        self.age = TextInput(
            label="2. Ваш возраст",
            placeholder="Введите ваш возраст (только цифры)",
            required=True,
            max_length=2
        )

        self.real_name = TextInput(
            label="3. Ваше настоящее имя",
            placeholder="Введите ваше настоящее имя",
            required=True,
            max_length=50
        )

        self.source = TextInput(
            label="4. Откуда узнали о семье?",
            placeholder="Например: от друга, с форума, видел в городе и т.д.",
            required=True,
            style=discord.TextStyle.paragraph,
            max_length=200
        )

        self.add_item(self.nickname)
        self.add_item(self.age)
        self.add_item(self.real_name)
        self.add_item(self.source)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            # Проверяем возраст
            try:
                age_int = int(self.age.value)
                if age_int < 14:
                    await interaction.response.send_message(
                        "❌ Вам должно быть не менее 14 лет для подачи заявки!",
                        ephemeral=True
                    )
                    return
            except ValueError:
                await interaction.response.send_message(
                    "❌ Пожалуйста, введите корректный возраст (только цифры)!",
                    ephemeral=True
                )
                return

            # Создаем заявку в БД
            app_id = self.db.create_application(
                user=interaction.user,
                nickname=self.nickname.value,
                age=age_int,
                real_name=self.real_name.value,
                source=self.source.value
            )

            # Логируем
            self.logger.application_event(
                "Подана новая заявка",
                str(interaction.user),
                app_id
            )
            self.db.add_log(
                action="application_submitted",
                user=interaction.user,
                details=f"ID заявки: {app_id}"
            )

            await interaction.response.send_message(
                f"✅ **Ваша заявка #{app_id} успешно отправлена!**\n\n"
                "📋 **Ожидайте рассмотрения администрацией**\n"
                "⏰ **Среднее время обработки:** 1-24 часа\n"
                "📬 **Ответ придет в личные сообщения**\n\n"
                "Спасибо за интерес к семье WAGNER! 👑",
                ephemeral=True
            )

        except Exception as e:
            self.logger.error(f"Ошибка при создании заявки: {str(e)}")
            await interaction.response.send_message(
                "❌ Произошла ошибка при отправке заявки. Попробуйте позже.",
                ephemeral=True
            )

class ApplicationView(View):
    def __init__(self, db, logger):
        super().__init__(timeout=None)
        self.db = db
        self.logger = logger

        apply_button = Button(
            label="📝 Подать заявку",
            style=discord.ButtonStyle.primary,
            custom_id="apply_button"
        )
        apply_button.callback = self.apply_callback
        self.add_item(apply_button)

    async def apply_callback(self, interaction: discord.Interaction):
        modal = ApplicationModal(self.db, self.logger)
        await interaction.response.send_modal(modal)

class ApplicationReviewView(View):
    def __init__(self, db, logger, application_id: int):
        super().__init__(timeout=None)
        self.db = db
        self.logger = logger
        self.application_id = application_id

        # Кнопка вызова на обзвон
        call_button = Button(
            label="📞 Вызов на обзвон",
            style=discord.ButtonStyle.success,
            custom_id=f"call_{application_id}"
        )
        call_button.callback = self.call_callback
        self.add_item(call_button)

        # Кнопка одобрения
        approve_button = Button(
            label="✅ Одобрено",
            style=discord.ButtonStyle.primary,
            custom_id=f"approve_{application_id}"
        )
        approve_button.callback = self.approve_callback
        self.add_item(approve_button)

        # Кнопка отказа
        reject_button = Button(
            label="❌ Отказ",
            style=discord.ButtonStyle.danger,
            custom_id=f"reject_{application_id}"
        )
        reject_button.callback = self.reject_callback
        self.add_item(reject_button)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # ID ролей для проверки заявок
        REVIEW_ROLES = [1458801623047340062, 1458801592215142485]
        user_roles = [role.id for role in interaction.user.roles]
        return any(role_id in REVIEW_ROLES for role_id in user_roles)

    async def call_callback(self, interaction: discord.Interaction):
        app = self.db.get_application(self.application_id)
        if not app:
            await interaction.response.send_message("❌ Заявка не найдена!", ephemeral=True)
            return

        guild = interaction.guild
        user = guild.get_member(app.user_id)
        if not user:
            await interaction.response.send_message("❌ Пользователь не найден на сервере!", ephemeral=True)
            return

        try:
            # Обновляем статус в БД
            self.db.update_application_status(
                app_id=self.application_id,
                status='called',
                reviewer=interaction.user
            )

            # Логируем
            self.logger.application_event(
                "Вызов на обзвон",
                app.user_name,
                self.application_id,
                str(interaction.user)
            )
            self.db.add_log(
                action="application_called",
                user=interaction.user,
                target=user,
                details=f"Заявка #{self.application_id}"
            )

            # Отправляем сообщение пользователю
            embed = discord.Embed(
                title="📞 ВЫЗОВ НА ОБЗВОН",
                description=(
                    f"**{user.mention}, вы были вызваны на обзвон!**\n\n"
                    "🕐 **Заходите в любой войс-канал** для прохождения собеседования\n"
                    "🎤 **Убедитесь, что микрофон работает**\n"
                    "👥 **Ожидайте подключения администратора**\n\n"
                    "**📋 Детали заявки:**\n"
                    f"• **ID заявки:** #{self.application_id}\n"
                    f"• **Ник в игре:** {app.nickname}\n"
                    f"• **Администратор:** {interaction.user.mention}\n\n"
                    "Ждем вас для дальнейшего общения! 👑"
                ),
                color=discord.Color.gold(),
                timestamp=datetime.datetime.now()
            )
            embed.set_footer(text="Семья WAGNER | Система заявок")

            await user.send(embed=embed)

            # Обновляем сообщение заявки
            original_embed = interaction.message.embeds[0]
            original_embed.color = discord.Color.gold()
            original_embed.add_field(
                name="📞 Статус",
                value=f"ВЫЗВАН НА ОБЗВОН\nАдминистратор: {interaction.user.mention}",
                inline=False
            )

            await interaction.message.edit(embed=original_embed)

            await interaction.response.send_message(
                f"✅ Пользователь {user.mention} вызван на обзвон!",
                ephemeral=True
            )

        except Exception as e:
            self.logger.error(f"Ошибка при вызове на обзвон: {str(e)}")
            await interaction.response.send_message(
                f"❌ Ошибка: {str(e)}",
                ephemeral=True
            )

    async def approve_callback(self, interaction: discord.Interaction):
        app = self.db.get_application(self.application_id)
        if not app:
            await interaction.response.send_message("❌ Заявка не найдена!", ephemeral=True)
            return

        guild = interaction.guild
        user = guild.get_member(app.user_id)
        if not user:
            await interaction.response.send_message("❌ Пользователь не найден на сервере!", ephemeral=True)
            return

        # ID ролей для выдачи
        MEMBER_ROLE_1 = 1458801407418171537
        MEMBER_ROLE_2 = 1458802152058126437

        try:
            # Получаем роли
            role1 = guild.get_role(MEMBER_ROLE_1)
            role2 = guild.get_role(MEMBER_ROLE_2)

            if not role1 or not role2:
                await interaction.response.send_message("❌ Роли не найдены на сервере!", ephemeral=True)
                return

            # Выдаем роли
            await user.add_roles(role1, role2)

            # Обновляем статус в БД
            self.db.update_application_status(
                app_id=self.application_id,
                status='approved',
                reviewer=interaction.user
            )

            # Логируем
            self.logger.application_event(
                "Заявка одобрена",
                app.user_name,
                self.application_id,
                str(interaction.user)
            )
            self.db.add_log(
                action="application_approved",
                user=interaction.user,
                target=user,
                details=f"Заявка #{self.application_id}, выданы роли: {role1.name}, {role2.name}"
            )

            # Отправляем сообщение пользователю
            embed = discord.Embed(
                title="🎉 ПОЗДРАВЛЯЕМ!",
                description=(
                    f"**Дорогой {user.name}, твоя заявка #{self.application_id} в семью WAGNER одобрена!**\n\n"
                    "🎮 **Теперь ты официальный член нашей семьи!**\n"
                    "👑 **В игре смени фамилию на: `WAGNER`**\n"
                    "📋 **Обязательно ознакомься с правилами семьи**\n"
                    "🎤 **Будь активен в голосовых каналах**\n\n"
                    "**🎁 Тебе выданы роли на сервере:**\n"
                    f"• {role1.mention}\n"
                    f"• {role2.mention}\n\n"
                    "**👑 Добро пожаловать в семью!** 💪"
                ),
                color=discord.Color.green(),
                timestamp=datetime.datetime.now()
            )
            embed.set_footer(text="Семья WAGNER | Добро пожаловать в семью!")

            await user.send(embed=embed)

            # Обновляем сообщение заявки
            original_embed = interaction.message.embeds[0]
            original_embed.color = discord.Color.green()
            original_embed.add_field(
                name="✅ Статус",
                value=f"ОДОБРЕНО\nАдминистратор: {interaction.user.mention}",
                inline=False
            )
            original_embed.add_field(
                name="🎉 Принят в семью",
                value=f"Пользователь получил роли: {role1.mention}, {role2.mention}",
                inline=False
            )

            await interaction.message.edit(embed=original_embed, view=None)

            await interaction.response.send_message(
                f"✅ Пользователь {user.mention} принят в семью и получил роли!",
                ephemeral=True
            )

        except Exception as e:
            self.logger.error(f"Ошибка при одобрении заявки: {str(e)}")
            await interaction.response.send_message(
                f"❌ Ошибка: {str(e)}",
                ephemeral=True
            )

    async def reject_callback(self, interaction: discord.Interaction):
        # Создаем модальное окно для указания причины отказа
        modal = RejectModal(self.db, self.logger, self.application_id)
        await interaction.response.send_modal(modal)

class RejectModal(Modal):
    def __init__(self, db, logger, application_id: int):
        super().__init__(title="❌ Укажите причину отказа")
        self.db = db
        self.logger = logger
        self.application_id = application_id

        self.reason = TextInput(
            label="Причина отказа",
            placeholder="Укажите подробную причину отказа заявки...",
            required=True,
            style=discord.TextStyle.paragraph,
            max_length=500
        )

        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):
        app = self.db.get_application(self.application_id)
        if not app:
            await interaction.response.send_message("❌ Заявка не найдена!", ephemeral=True)
            return

        guild = interaction.guild
        user = guild.get_member(app.user_id)
        if not user:
            await interaction.response.send_message("❌ Пользователь не найден на сервере!", ephemeral=True)
            return

        try:
            # Обновляем статус в БД
            self.db.update_application_status(
                app_id=self.application_id,
                status='rejected',
                reviewer=interaction.user,
                reason=self.reason.value
            )

            # Логируем
            self.logger.application_event(
                "Заявка отклонена",
                app.user_name,
                self.application_id,
                str(interaction.user)
            )
            self.db.add_log(
                action="application_rejected",
                user=interaction.user,
                target=user,
                details=f"Заявка #{self.application_id}, причина: {self.reason.value[:100]}..."
            )

            # Отправляем сообщение пользователю
            embed = discord.Embed(
                title="❌ ЗАЯВКА ОТКЛОНЕНА",
                description=(
                    f"**К сожалению, ваша заявка #{self.application_id} в семью WAGNER была отклонена.**\n\n"
                    f"📋 **Причина отказа:**\n{self.reason.value}\n\n"
                    "💡 **Вы можете подать заявку повторно через 14 дней,**\n"
                    "**если исправите указанные недочеты.**\n\n"
                    "**📞 По вопросам обращайтесь к администрации**\n\n"
                    "Удачи в дальнейших поисках! 🤝"
                ),
                color=discord.Color.red(),
                timestamp=datetime.datetime.now()
            )
            embed.set_footer(text="Семья WAGNER | Система заявок")

            await user.send(embed=embed)

            # Обновляем сообщение заявки
            message = await interaction.channel.fetch_message(interaction.message.id)
            original_embed = message.embeds[0]
            original_embed.color = discord.Color.red()
            original_embed.add_field(
                name="❌ Статус",
                value=f"ОТКЛОНЕНО\nАдминистратор: {interaction.user.mention}",
                inline=False
            )
            original_embed.add_field(
                name="📋 Причина",
                value=self.reason.value,
                inline=False
            )

            await message.edit(embed=original_embed, view=None)

            await interaction.response.send_message(
                f"✅ Пользователю {user.mention} отправлено уведомление об отказе.",
                ephemeral=True
            )

        except Exception as e:
            self.logger.error(f"Ошибка при отклонении заявки: {str(e)}")
            await interaction.response.send_message(
                f"❌ Ошибка: {str(e)}",
                ephemeral=True
            )
