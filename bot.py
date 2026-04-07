"""
Telegram ↔ Claude Code Bot — Full Access Mode
Claude hat vollen Zugriff auf das Dateisystem im Arbeitsverzeichnis.
"""

import asyncio
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ParseMode, ChatAction

from config.settings import TELEGRAM_BOT_TOKEN, ALLOWED_USER_ID, validate
from claude_runner import (
    ask_claude,
    check_claude_available,
    get_workdir,
    set_workdir,
    DEFAULT_WORKDIR,
)
from session_manager import sessions

logging.basicConfig(
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_MAX_LENGTH = 4000  # etwas unter 4096 für Sicherheitspuffer


# ── Sicherheit ────────────────────────────────────────────────
def is_allowed(update: Update) -> bool:
    return update.effective_user.id == ALLOWED_USER_ID


# ── Hilfsfunktionen ───────────────────────────────────────────
def split_message(text: str, max_len: int = TELEGRAM_MAX_LENGTH) -> list[str]:
    if len(text) <= max_len:
        return [text]
    chunks = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    return chunks


async def send_long(update: Update, text: str) -> None:
    chunks = split_message(text)
    for i, chunk in enumerate(chunks):
        if len(chunks) > 1:
            chunk = f"[{i+1}/{len(chunks)}]\n{chunk}"
        await update.message.reply_text(chunk)


# ── Commands ──────────────────────────────────────────────────
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    available = await check_claude_available()
    status = "✅ Claude CLI erreichbar" if available else "❌ Claude CLI nicht gefunden"
    workdir = get_workdir(update.effective_user.id)
    await update.message.reply_text(
        f"👋 *Claude Code Bot — Full Access*\n\n"
        f"{status}\n"
        f"📁 Arbeitsverzeichnis: `{workdir}`\n\n"
        f"Ich kann auf deinem PC:\n"
        f"• Dateien & Projekte erstellen\n"
        f"• Code schreiben & ausführen\n"
        f"• Shell-Befehle laufen lassen\n"
        f"• Alles was Claude Code kann\n\n"
        f"*Befehle:*\n"
        f"/cd `Pfad` — Verzeichnis wechseln\n"
        f"/pwd — aktuelles Verzeichnis\n"
        f"/ls — Verzeichnis auflisten\n"
        f"/reset — Kontext löschen\n"
        f"/status — System-Status\n"
        f"/help — Hilfe",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    await update.message.reply_text(
        "*Claude Code Bot — Hilfe*\n\n"
        "*Beispiele was du schreiben kannst:*\n"
        "• `Erstelle ein neues Python Projekt namens test-app`\n"
        "• `Schreib mir eine FastAPI App mit User-Login`\n"
        "• `Erstelle eine index.html mit modernem Design`\n"
        "• `Führe das Script main.py aus`\n"
        "• `Zeig mir alle Dateien im Projekt`\n"
        "• `Was macht diese Funktion: def foo(x): ...`\n\n"
        "*Verzeichnis-Befehle:*\n"
        "/cd `C:\\Users\\User\\Desktop\\Projects\\mein-projekt`\n"
        "/pwd — wo bin ich gerade\n"
        "/ls — Inhalt anzeigen\n\n"
        "*Sonstiges:*\n"
        "/reset — Gesprächskontext löschen\n"
        "/status — Claude & System Check",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_pwd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    workdir = get_workdir(update.effective_user.id)
    await update.message.reply_text(f"📁 `{workdir}`", parse_mode=ParseMode.MARKDOWN)


async def cmd_cd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    args = context.args
    if not args:
        await update.message.reply_text(
            "Verwendung: `/cd C:\\Pfad\\zum\\Verzeichnis`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return
    path = " ".join(args)
    if set_workdir(update.effective_user.id, path):
        await update.message.reply_text(
            f"✅ Verzeichnis gewechselt zu:\n`{path}`",
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        await update.message.reply_text(
            f"❌ Verzeichnis nicht gefunden:\n`{path}`",
            parse_mode=ParseMode.MARKDOWN,
        )


async def cmd_ls(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    import os
    workdir = get_workdir(update.effective_user.id)
    try:
        entries = os.listdir(workdir)
        dirs  = [f"📁 {e}" for e in entries if os.path.isdir(os.path.join(workdir, e))]
        files = [f"📄 {e}" for e in entries if os.path.isfile(os.path.join(workdir, e))]
        lines = sorted(dirs) + sorted(files)
        text = f"`{workdir}`\n\n" + "\n".join(lines) if lines else f"`{workdir}`\n\n_(leer)_"
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        await update.message.reply_text(f"❌ Fehler: {e}")


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    sessions.reset(update.effective_user.id)
    await update.message.reply_text("🔄 Kontext zurückgesetzt.")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return
    msg = await update.message.reply_text("🔍 Prüfe Status...")
    available = await check_claude_available()
    workdir = get_workdir(update.effective_user.id)
    import os
    dir_exists = os.path.isdir(workdir)
    await msg.edit_text(
        f"*System Status*\n\n"
        f"{'✅' if available else '❌'} Claude CLI\n"
        f"{'✅' if dir_exists else '❌'} Arbeitsverzeichnis: `{workdir}`\n"
        f"💬 Nachrichten im Kontext: {sessions.count(update.effective_user.id)}",
        parse_mode=ParseMode.MARKDOWN,
    )


# ── Haupthandler ──────────────────────────────────────────────
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update): return

    user_id   = update.effective_user.id
    user_text = update.message.text.strip()
    if not user_text: return

    workdir = get_workdir(user_id)
    logger.info("Nachricht von %d in '%s': %s...", user_id, workdir, user_text[:60])

    # Typing indicator — erneuert sich alle 4s solange Claude arbeitet
    chat_id = update.effective_chat.id
    typing_active = True

    async def keep_typing():
        while typing_active:
            await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
            await asyncio.sleep(4)

    typing_task = asyncio.create_task(keep_typing())

    # Kontext aufbauen
    ctx = sessions.get_context(user_id)
    if ctx:
        full_prompt = f"Bisheriger Verlauf:\n{ctx}\n\nNeue Aufgabe: {user_text}"
    else:
        full_prompt = user_text

    # Claude aufrufen — mit vollem Dateisystem-Zugriff im Arbeitsverzeichnis
    answer = await ask_claude(full_prompt, user_id)

    typing_active = False
    typing_task.cancel()

    # Session aktualisieren
    sessions.add(user_id, "user", user_text)
    sessions.add(user_id, "assistant", answer[:500])

    await send_long(update, answer)
    logger.info("Antwort an %d gesendet (%d Zeichen)", user_id, len(answer))


# ── Start ─────────────────────────────────────────────────────
def main() -> None:
    validate()
    logger.info("Starte Claude Code Bot — Full Access Mode")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start",  cmd_start))
    app.add_handler(CommandHandler("help",   cmd_help))
    app.add_handler(CommandHandler("pwd",    cmd_pwd))
    app.add_handler(CommandHandler("cd",     cmd_cd))
    app.add_handler(CommandHandler("ls",     cmd_ls))
    app.add_handler(CommandHandler("reset",  cmd_reset))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot läuft. Ctrl+C zum Stoppen.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
