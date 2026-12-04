"""Day 9: Telegram capstone with owner review buttons and optional Gmail alerts."""

import logging
import os
import smtplib
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.notifications import send_owner_email
from loan_agent.store import LoanStore
from loan_agent.workflow import build_workflow

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.effective_message is None:
        return
    user_id = str(update.effective_user.id)
    config = {"configurable": {"thread_id": user_id}}
    text = update.effective_message.text or ""
    result = context.application.bot_data["workflow"].invoke(
        {"messages": [HumanMessage(text)], "customer_id": user_id},
        config,
    )

    await update.effective_message.reply_text(str(result["messages"][-1].content))
    application_id = result.get("application_id", "")
    if application_id and result.get("application_created"):
        store = context.application.bot_data["store"]
        record = store.get_application(application_id, user_id)
        owner_chat_id = context.application.bot_data["owner_chat_id"]
        if record and owner_chat_id:
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Accept follow-up", callback_data=f"review:{application_id}:OWNER_ACCEPTED_FOR_FOLLOW_UP"),
                    InlineKeyboardButton("Close request", callback_data=f"review:{application_id}:DECLINED_BY_OWNER"),
                ],
                [InlineKeyboardButton("Need more info", callback_data=f"review:{application_id}:NEEDS_INFORMATION")],
            ])
            try:
                await context.application.bot.send_message(
                    chat_id=owner_chat_id,
                    text=(
                        f"Human review needed: {record['application_id']}\n"
                        f"Applicant: {record['applicant_name']}\n"
                        f"Type: {record['loan_type']} | Amount: Rs {record['amount']:,.0f}\n"
                        f"Term: {record['term_months']} months\n"
                        "These are request details, not a credit decision."
                    ),
                    reply_markup=keyboard,
                )
            except TelegramError:
                logger.exception("Owner Telegram notification failed for %s", application_id)
        try:
            sent = send_owner_email(
                f"Loan support request {application_id} needs review",
                f"A consented request {application_id} is pending in the configured application store. "
                "Review it there. This is not a lender decision.",
            )
        except (OSError, ValueError, smtplib.SMTPException):
            logger.exception("Owner email notification failed for %s", application_id)
        else:
            if not sent:
                logger.info("Email notification skipped; Gmail is not configured.")


async def my_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is not None and update.effective_message is not None:
        await update.effective_message.reply_text(f"Your Telegram user ID is {update.effective_user.id}.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message is not None:
        await update.effective_message.reply_text(
            "I can explain the sample loan policy, estimate EMI from a rate you provide, "
            "and collect a request for human follow-up. I am not a lender and cannot decide eligibility. "
            "For an application, I will explain data use and ask for consent first. Never send bank "
            "details, passwords, OTPs, or identity documents."
        )


async def on_owner_review(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    owner_chat_id = context.application.bot_data["owner_chat_id"]
    if not owner_chat_id or query.from_user.id != owner_chat_id:
        await query.answer("Only the configured owner can record a review.", show_alert=True)
        return
    parts = (query.data or "").split(":")
    if len(parts) != 3 or parts[0] != "review":
        await query.answer("Invalid review action.", show_alert=True)
        return
    _, application_id, status = parts
    try:
        updated = context.application.bot_data["store"].set_application_status(application_id, status)
    except ValueError as error:
        await query.answer(str(error), show_alert=True)
        return
    if not updated:
        await query.answer("Request not found or already reviewed.", show_alert=True)
        return
    await query.answer("Owner review recorded.")
    await query.edit_message_reply_markup(reply_markup=None)
    if query.message is not None:
        await query.message.reply_text(
            f"{application_id}: owner review status recorded as {status}. "
            "This is not a lender's credit decision."
        )


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Telegram update failed", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message is not None:
        await update.effective_message.reply_text(
            "I could not complete that request. Please retry or contact a human."
        )


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN is required. Add your BotFather token to .env.")
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is required. Add it to .env.")
    owner_id_value = os.getenv("OWNER_CHAT_ID", "").strip()
    try:
        owner_chat_id = int(owner_id_value) if owner_id_value else None
    except ValueError:
        sys.exit("OWNER_CHAT_ID must be the numeric Telegram user/chat ID.")

    store = LoanStore()
    application = Application.builder().token(token).build()
    application.bot_data["store"] = store
    application.bot_data["workflow"] = build_workflow(store=store)
    application.bot_data["owner_chat_id"] = owner_chat_id
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("myid", my_id))
    application.add_handler(CallbackQueryHandler(on_owner_review, pattern=r"^review:"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    application.add_error_handler(on_error)
    print(f"Telegram loan support bot running. Request store: {store.backend}")
    application.run_polling()


if __name__ == "__main__":
    main()
