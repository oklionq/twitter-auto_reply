"""
Telegram Bot handlers and UI for X Reply Agent
"""
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from loguru import logger
from src.database.database import Database
from src.utils.config import Config


# FSM States for settings
class SettingsStates(StatesGroup):
    waiting_for_keyword = State()
    waiting_for_prompt = State()
    waiting_for_account = State()
    waiting_for_freshness = State()


class TelegramBot:
    def __init__(self, db: Database):
        self.bot = Bot(token=Config.TELEGRAM_BOT_TOKEN)
        self.dp = Dispatcher()
        self.db = db
        self.router = Router()
        self.monitoring_active = False
        self.twitter_monitor = None  # Will be set from main.py
        self.admin_chat_id = 5480183115  # Fixed admin chat ID

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register all command and callback handlers"""
        self.router.message(Command("start"))(self.cmd_start)
        self.router.message(Command("menu"))(self.cmd_menu)
        self.router.message(F.text == "🎛 Control Panel")(self.show_control_panel)
        self.router.message(F.text == "⚙️ Settings")(self.show_settings)
        self.router.message(F.text == "📝 Prompt Settings")(self.show_prompt_settings)
        self.router.message(F.text == "📊 Statistics")(self.show_statistics)
        self.router.message(F.text == "🔙 Back to Menu")(self.cmd_menu)

        # Control panel callbacks
        self.router.callback_query(F.data == "start_monitoring")(self.start_monitoring)
        self.router.callback_query(F.data == "stop_monitoring")(self.stop_monitoring)
        self.router.callback_query(F.data == "toggle_auto_mode")(self.toggle_auto_mode)

        # Settings callbacks
        self.router.callback_query(F.data == "add_keyword")(self.add_keyword_prompt)
        self.router.callback_query(F.data == "remove_keyword")(self.remove_keyword_menu)
        self.router.callback_query(F.data.startswith("remove_kw_"))(self.remove_keyword_confirm)
        self.router.callback_query(F.data == "view_keywords")(self.view_keywords)
        self.router.callback_query(F.data == "update_prompt")(self.update_prompt_prompt)
        self.router.callback_query(F.data == "change_freshness")(self.change_freshness_prompt)

        # Approval callbacks
        self.router.callback_query(F.data.startswith("approve_"))(self.approve_reply)
        self.router.callback_query(F.data.startswith("regenerate_"))(self.regenerate_reply)
        self.router.callback_query(F.data.startswith("reject_"))(self.reject_reply)

        # FSM handlers
        self.router.message(SettingsStates.waiting_for_keyword)(self.process_new_keyword)
        self.router.message(SettingsStates.waiting_for_prompt)(self.process_new_prompt)
        self.router.message(SettingsStates.waiting_for_freshness)(self.process_new_freshness)

        self.dp.include_router(self.router)

    def get_main_keyboard(self) -> ReplyKeyboardMarkup:
        """Main menu keyboard"""
        keyboard = [
            [KeyboardButton(text="🎛 Control Panel"), KeyboardButton(text="⚙️ Settings")],
            [KeyboardButton(text="📝 Prompt Settings"), KeyboardButton(text="📊 Statistics")]
        ]
        return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

    async def cmd_start(self, message: Message):
        """Handle /start command"""
        # Save admin chat ID
        self.admin_chat_id = message.chat.id

        welcome_text = (
            "🤖 <b>X Reply Agent</b>\n\n"
            "Автоматический агент для ответов в Twitter/X с AI-генерацией.\n\n"
            "Используйте меню ниже для управления ботом:\n"
            "🎛 <b>Control Panel</b> - Запуск/остановка мониторинга\n"
            "⚙️ <b>Settings</b> - Управление ключевыми словами\n"
            "📝 <b>Prompt Settings</b> - Настройка AI промпта\n"
            "📊 <b>Statistics</b> - Статистика работы\n"
        )
        await message.answer(welcome_text, reply_markup=self.get_main_keyboard(), parse_mode="HTML")

    async def cmd_menu(self, message: Message):
        """Show main menu"""
        await message.answer("📋 Главное меню:", reply_markup=self.get_main_keyboard())

    async def show_control_panel(self, message: Message):
        """Show control panel with inline buttons"""
        status = "🟢 Активен" if self.monitoring_active else "🔴 Остановлен"
        auto_mode = await self.db.get_setting("auto_mode") or "false"
        auto_status = "✅ Включен" if auto_mode == "true" else "❌ Выключен"

        today_count = await self.db.get_today_reply_count()

        text = (
            f"🎛 <b>Control Panel</b>\n\n"
            f"Статус мониторинга: {status}\n"
            f"Авто-режим: {auto_status}\n"
            f"Ответов сегодня: {today_count}/{Config.MAX_REPLIES_PER_DAY}\n"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="▶️ Запустить" if not self.monitoring_active else "⏸ Остановить",
                    callback_data="start_monitoring" if not self.monitoring_active else "stop_monitoring"
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"🤖 Авто-режим: {'ON' if auto_mode == 'true' else 'OFF'}",
                    callback_data="toggle_auto_mode"
                )
            ]
        ])

        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def show_settings(self, message: Message):
        """Show settings menu"""
        keywords = await self.db.get_keywords()
        keywords_text = ", ".join(keywords) if keywords else "Нет ключевых слов"
        freshness_hours = await self.db.get_setting("feed_freshness_hours") or "3"

        text = (
            f"⚙️ <b>Settings</b>\n\n"
            f"Feed freshness filter: {freshness_hours} hours\n"
            f"Active keywords: {len(keywords)}\n\n"
            f"<i>Keywords (legacy, not used with feed scraping):</i>\n<code>{keywords_text}</code>\n"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏰ Change freshness filter", callback_data="change_freshness")],
            [InlineKeyboardButton(text="➕ Add keyword", callback_data="add_keyword")],
            [InlineKeyboardButton(text="➖ Remove keyword", callback_data="remove_keyword")],
            [InlineKeyboardButton(text="👁 View all keywords", callback_data="view_keywords")]
        ])

        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def show_prompt_settings(self, message: Message):
        """Show prompt settings"""
        current_prompt = await self.db.get_setting("system_prompt")

        text = (
            f"📝 <b>Prompt Settings</b>\n\n"
            f"Текущий системный промпт:\n\n"
            f"<code>{current_prompt}</code>\n"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить промпт", callback_data="update_prompt")]
        ])

        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def show_statistics(self, message: Message):
        """Show bot statistics"""
        today_count = await self.db.get_today_reply_count()
        keywords = await self.db.get_keywords()

        text = (
            f"📊 <b>Statistics</b>\n\n"
            f"Ответов сегодня: {today_count}/{Config.MAX_REPLIES_PER_DAY}\n"
            f"Активных ключевых слов: {len(keywords)}\n"
            f"Лимит в день: {Config.MAX_REPLIES_PER_DAY}\n"
            f"Задержка между ответами: {Config.MIN_DELAY_SECONDS}-{Config.MAX_DELAY_SECONDS}с\n"
        )

        await message.answer(text, parse_mode="HTML")

    # Control Panel Callbacks
    async def start_monitoring(self, callback: CallbackQuery):
        """Start Twitter monitoring"""
        if self.twitter_monitor:
            await self.twitter_monitor.start()
            self.monitoring_active = True
            await callback.answer("✅ Мониторинг запущен!")
            await callback.message.edit_text(
                "🟢 Мониторинг активен\n\nБот начал отслеживать твиты по ключевым словам.",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="⏸ Остановить", callback_data="stop_monitoring")]
                ])
            )
            logger.info("Monitoring started")
        else:
            await callback.answer("❌ Twitter client не инициализирован", show_alert=True)

    async def stop_monitoring(self, callback: CallbackQuery):
        """Stop Twitter monitoring"""
        if self.twitter_monitor:
            await self.twitter_monitor.stop()
            self.monitoring_active = False
            await callback.answer("⏸ Мониторинг остановлен")
            await callback.message.edit_text(
                "🔴 Мониторинг остановлен",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="▶️ Запустить", callback_data="start_monitoring")]
                ])
            )
            logger.info("Monitoring stopped")
        else:
            await callback.answer("❌ Twitter monitor не найден", show_alert=True)

    async def toggle_auto_mode(self, callback: CallbackQuery):
        """Toggle auto mode on/off"""
        current = await self.db.get_setting("auto_mode") or "false"
        new_value = "false" if current == "true" else "true"
        await self.db.update_setting("auto_mode", new_value)

        status = "включен" if new_value == "true" else "выключен"
        await callback.answer(f"🤖 Авто-режим {status}")

        # Refresh control panel
        await self.show_control_panel(callback.message)

    # Settings Callbacks
    async def add_keyword_prompt(self, callback: CallbackQuery, state: FSMContext):
        """Prompt user to add keyword"""
        await callback.message.answer("Введите новое ключевое слово:")
        await state.set_state(SettingsStates.waiting_for_keyword)
        await callback.answer()

    async def process_new_keyword(self, message: Message, state: FSMContext):
        """Process new keyword from user"""
        keyword = message.text.strip()
        await self.db.add_keyword(keyword)
        await message.answer(f"✅ Ключевое слово '<b>{keyword}</b>' добавлено!", parse_mode="HTML")
        await state.clear()

    async def remove_keyword_menu(self, callback: CallbackQuery):
        """Show menu to remove keywords"""
        keywords = await self.db.get_keywords()

        if not keywords:
            await callback.answer("Нет ключевых слов для удаления")
            return

        keyboard = []
        for kw in keywords:
            keyboard.append([InlineKeyboardButton(
                text=f"❌ {kw}",
                callback_data=f"remove_kw_{kw}"
            )])

        await callback.message.edit_text(
            "Выберите ключевое слово для удаления:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
        )

    async def remove_keyword_confirm(self, callback: CallbackQuery):
        """Confirm keyword removal"""
        keyword = callback.data.replace("remove_kw_", "")
        await self.db.remove_keyword(keyword)
        await callback.answer(f"✅ Удалено: {keyword}")
        await callback.message.edit_text(f"Ключевое слово '<b>{keyword}</b>' удалено", parse_mode="HTML")

    async def view_keywords(self, callback: CallbackQuery):
        """View all keywords"""
        keywords = await self.db.get_keywords()
        text = "📋 <b>Активные ключевые слова:</b>\n\n" + "\n".join([f"• {kw}" for kw in keywords])
        await callback.message.edit_text(text, parse_mode="HTML")

    async def update_prompt_prompt(self, callback: CallbackQuery, state: FSMContext):
        """Prompt user to update system prompt"""
        await callback.message.answer(
            "Введите новый системный промпт для OpenAI:\n\n"
            "<i>Пример: 'Ты эксперт в AI. Отвечай кратко, профессионально и с юмором.'</i>",
            parse_mode="HTML"
        )
        await state.set_state(SettingsStates.waiting_for_prompt)
        await callback.answer()

    async def process_new_prompt(self, message: Message, state: FSMContext):
        """Process new system prompt"""
        new_prompt = message.text.strip()
        await self.db.update_setting("system_prompt", new_prompt)
        await message.answer("✅ Системный промпт обновлен!")
        await state.clear()

    async def change_freshness_prompt(self, callback: CallbackQuery, state: FSMContext):
        """Prompt user to change freshness hours"""
        await callback.message.answer(
            "Enter new freshness filter in hours (1-24):\n\n"
            "<i>Only tweets posted within this timeframe will be processed.</i>",
            parse_mode="HTML"
        )
        await state.set_state(SettingsStates.waiting_for_freshness)
        await callback.answer()

    async def process_new_freshness(self, message: Message, state: FSMContext):
        """Process new freshness value"""
        try:
            hours = int(message.text.strip())
            if hours < 1 or hours > 24:
                await message.answer("❌ Please enter a value between 1 and 24 hours")
                return

            await self.db.update_setting("feed_freshness_hours", str(hours))
            await message.answer(f"✅ Freshness filter updated to {hours} hours")
            await state.clear()
        except ValueError:
            await message.answer("❌ Please enter a valid number")

    # Approval Callbacks (will be used in Phase 4)
    async def approve_reply(self, callback: CallbackQuery):
        """Approve and post reply to Twitter"""
        tweet_id = callback.data.replace("approve_", "")

        if not self.twitter_monitor or tweet_id not in self.twitter_monitor.pending_tweets:
            await callback.answer("❌ Tweet data not found", show_alert=True)
            return

        await callback.answer("✅ Posting reply...")
        await callback.message.edit_text("⏳ Posting reply to Twitter...")

        # Get tweet data
        pending_data = self.twitter_monitor.pending_tweets[tweet_id]
        reply_text = pending_data['reply']

        # Post reply
        success = await self.twitter_monitor.post_approved_reply(tweet_id, reply_text)

        if success:
            await callback.message.edit_text(
                f"✅ <b>Reply posted successfully!</b>\n\n"
                f"Tweet ID: {tweet_id}\n"
                f"Reply: <code>{reply_text}</code>",
                parse_mode="HTML"
            )
            # Remove from pending
            del self.twitter_monitor.pending_tweets[tweet_id]
            # ✅ NEW: Remove timestamp to stop timeout check
            self.twitter_monitor.pending_tweets_timestamps.pop(tweet_id, None)
        else:
            await callback.message.edit_text(
                f"❌ <b>Failed to post reply</b>\n\n"
                f"Please check logs for details.",
                parse_mode="HTML"
            )

        logger.info(f"Reply {'approved and posted' if success else 'failed'} for tweet {tweet_id}")

    async def regenerate_reply(self, callback: CallbackQuery):
        """Regenerate reply with OpenAI"""
        tweet_id = callback.data.replace("regenerate_", "")

        if not self.twitter_monitor or tweet_id not in self.twitter_monitor.pending_tweets:
            await callback.answer("❌ Tweet data not found", show_alert=True)
            return

        await callback.answer("🔄 Regenerating...")
        await callback.message.edit_text("⏳ Generating new reply...")

        # Get tweet data
        pending_data = self.twitter_monitor.pending_tweets[tweet_id]
        tweet = pending_data['tweet']

        # ✅ NEW: Reset timestamp on regenerate (user is still engaged)
        from datetime import datetime
        self.twitter_monitor.pending_tweets_timestamps[tweet_id] = datetime.now()

        try:
            # Generate new reply
            new_reply = await self.twitter_monitor.openai.generate_reply(
                tweet_text=tweet['text'],
                tweet_author=tweet['author'],
                regenerate=True
            )

            # Update pending data
            self.twitter_monitor.pending_tweets[tweet_id]['reply'] = new_reply

            # Create new approval keyboard
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Approve & Post", callback_data=f"approve_{tweet_id}"),
                    InlineKeyboardButton(text="🔄 Regenerate", callback_data=f"regenerate_{tweet_id}")
                ],
                [
                    InlineKeyboardButton(text="❌ Reject", callback_data=f"reject_{tweet_id}")
                ]
            ])

            # Update message with new reply
            message_text = (
                f"🐦 <b>New Tweet Found</b>\n\n"
                f"👤 Author: @{tweet['author']} ({tweet['author_name']})\n"
                f"📝 Tweet:\n<code>{tweet['text']}</code>\n\n"
                f"🤖 <b>Generated Reply (Regenerated):</b>\n<code>{new_reply}</code>\n\n"
                f"📊 Stats: ❤️ {tweet['likes']} | 🔄 {tweet['retweets']} | 💬 {tweet['replies']}\n"
                f"🔗 {tweet['url']}\n\n"
                f"⏱️ <i>Auto-skip in 30 minutes if no response</i>"
            )

            await callback.message.edit_text(
                message_text,
                reply_markup=keyboard,
                parse_mode="HTML",
                disable_web_page_preview=True
            )

            logger.info(f"Regenerated reply for tweet {tweet_id}")

        except Exception as e:
            logger.error(f"Failed to regenerate reply: {e}")
            await callback.message.edit_text(
                f"❌ <b>Failed to regenerate reply</b>\n\n"
                f"Error: {str(e)}",
                parse_mode="HTML"
            )

    async def reject_reply(self, callback: CallbackQuery):
        """Reject reply"""
        tweet_id = callback.data.replace("reject_", "")

        if self.twitter_monitor and tweet_id in self.twitter_monitor.pending_tweets:
            # Remove from pending
            del self.twitter_monitor.pending_tweets[tweet_id]
            # ✅ NEW: Remove timestamp to stop timeout check
            self.twitter_monitor.pending_tweets_timestamps.pop(tweet_id, None)

        await callback.answer("❌ Reply rejected")
        await callback.message.edit_text("❌ <b>Reply rejected</b>", parse_mode="HTML")
        logger.info(f"Reply rejected for tweet {tweet_id}")

    async def start(self):
        """Start the bot"""
        logger.info("Starting Telegram bot...")
        await self.dp.start_polling(self.bot)

    async def stop(self):
        """Stop the bot"""
        logger.info("Stopping Telegram bot...")
        await self.bot.session.close()
