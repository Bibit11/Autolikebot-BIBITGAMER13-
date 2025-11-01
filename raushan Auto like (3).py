import asyncio
import logging
import httpx
import json
import os
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext

# BOT CONFIGURATION
BOT_TOKEN ="8494132103:AAFG4lq727wTwZnwlWmzNWb1QFj78-wI-9E"
OWNER_ID = 8050225492
GROUP_CHAT_ID =-5023049805
API_TIMEOUT = 60
MAX_CONCURRENT_REQUESTS = 1
request_semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

# FILE PATHS
AUTOLIKE_FILE = "autolike.json"

# LOGGING SETUP
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# DATA HANDLING FUNCTIONS
def load_json_file(file_path):
    try:
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"Error loading {file_path}: {e}")
        return {}

def save_json_file(file_path, data):
    try:
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logger.error(f"Error saving {file_path}: {e}")

# LOAD DATA
autolike_config = load_json_file(AUTOLIKE_FILE)

# API REQUEST
async def make_api_request(region: str, uid: str) -> dict:
    region = region.lower()
    api_url = "https://free-like-api-aditya-ff.onrender.com/like?uid={uid}&server_name={server_name}&key=@adityaapis"
    
    try:
        async with request_semaphore:
            async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
                response = await client.get(api_url)
                return response.json()
    except httpx.TimeoutException:
        return {"status": 0, "message": "SERVER DOWN TRY AFTER SOMETIME"}
    except Exception as e:
        logger.error(f"API request error: {e}")
        return {"status": 0, "message": "An error occurred while processing your request"}

# START COMMAND
async def start_command(update: Update, context: CallbackContext) -> None:
    await update.message.reply_text(
        "📣 Auto-Likes System Now Available! 👑\n\n"
        "Price: ₹15 per UID💸💸\n"
        "Duration: 30 Days 🏪\n\n"
        "Benefits 💯\n"
        "⭐️ No manual effort needed\n"
        "⭐️ Receive 100 automatic likes daily on your profile\n"
        "⭐️ Consistent engagement for a full month\n\n"
        "Boost your visibility effortlessly with our Auto-Likes system!\n"
        "DM: @bibitgamer13 ✅"
    )

# AUTOLIKE COMMAND
async def autolike_command(update: Update, context: CallbackContext) -> None:
    user_id = update.effective_user.id
    if user_id != OWNER_ID:
        await update.message.reply_text("❌ This command is only for the bot owner!")
        return

    args = context.args
    if len(args) != 3:
        await update.message.reply_text("❌ Usage: /autolike <region> <uid> <days>")
        return

    region, uid, days = args
    try:
        days = int(days)
        if days <= 0:
            raise ValueError("Days must be a positive integer")
    except ValueError:
        await update.message.reply_text("❌ Days must be a valid positive integer!")
        return

    # Store configuration without making an API request
    join_date = datetime.now().strftime('%Y-%m-%d')
    expiry_date = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')
    autolike_config[uid] = {
        "region": region,
        "uid": uid,
        "join_date": join_date,
        "expiry_date": expiry_date,
        "last_like_date": None,
        "last_like_count": 0,
        "game_name": "Unknown"  # Default value, will be updated during auto_like
    }
    save_json_file(AUTOLIKE_FILE, autolike_config)
    await update.message.reply_text(
        f"✅ Autolike scheduled for UID {uid} in region {region} for {days} days until {expiry_date}. Player name will be fetched during the first auto-like."
    )

# REMOVE COMMAND
async def remove_command(update: Update, context: CallbackContext) -> None:
    user_id = update.effective_user.id
    if user_id != OWNER_ID:
        await update.message.reply_text("❌ This command is only for the bot owner!")
        return

    args = context.args
    if len(args) != 1:
        await update.message.reply_text("❌ Usage: /remove <uid>")
        return

    uid = args[0]
    if uid in autolike_config:
        game_name = autolike_config[uid].get("game_name", "Unknown")
        del autolike_config[uid]
        save_json_file(AUTOLIKE_FILE, autolike_config)
        await update.message.reply_text(f"✅ UID {uid} (Player: {game_name}) removed from autolike schedule.")
    else:
        await update.message.reply_text(f"❌ UID {uid} not found in autolike schedule.")

# STATUS COMMAND
async def status_command(update: Update, context: CallbackContext) -> None:
    if not autolike_config:
        await update.message.reply_text("📊 Autolike Bot Status:\nNo UIDs are currently scheduled.")
        return

    current_date = datetime.now().date().strftime('%Y-%m-%d')
    status_message = "📊 Autolike Bot Status:\n\n"
    messages = []
    max_message_length = 4096  # Telegram message length limit

    for uid, data in autolike_config.items():
        likes_status = "No likes received today"
        like_count = data.get("last_like_count", 0)
        last_like_date = data.get("last_like_date")
        if last_like_date == current_date and like_count > 0:
            likes_status = f"Received {like_count} likes today"

        user_status = (
            f"👤 Player Name: {data.get('game_name', 'Unknown')}\n"
            f"🆔 UID: {uid}\n"
            f"📈 Today Like Status: {likes_status}\n"
            f"➕ Likes Added: {like_count}\n"
            f"📅 Join Date: {data.get('join_date', 'Unknown')}\n"
            f"⏳ Expiry Date: {data.get('expiry_date', 'Unknown')}\n\n"
        )

        # Check if adding this user_status exceeds the message length
        if len(status_message) + len(user_status) > max_message_length - 100:  # Reserve space for footer
            messages.append(status_message)
            status_message = "📊 Autolike Bot Status (Continued):\n\n"

        status_message += user_status

    # Add the total UIDs count to the final message
    status_message += f"Total UIDs scheduled: {len(autolike_config)}"
    messages.append(status_message)

    # Send each message part
    for i, msg in enumerate(messages, 1):
        await update.message.reply_text(msg)

# MESSAGE HANDLER FOR AUTOLIKE QUERIES
async def handle_message(update: Update, context: CallbackContext) -> None:
    message_text = update.message.text.lower()
    if "autolike" in message_text or "auto-like" in message_text:
        await update.message.reply_text(
            "📣 Auto-Likes System Now Available! 👑\n\n"
            "Price: ₹15 per UID💸💸\n"
            "Duration: 30 Days 🏪\n\n"
            "Benefits 💯\n"
            "⭐️ No manual effort needed\n"
            "⭐️ Receive 100 automatic likes daily on your profile\n"
            "⭐️ Consistent engagement for a full month\n\n"
            "Boost your visibility effortlessly with our Auto-Likes system!\n"
            "DM: @bibitgamer13 ✅"
        )

# BACKGROUND TASK
async def auto_like(context: CallbackContext):
    if not autolike_config:
        return

    current_date = datetime.now().date()
    for uid, data in list(autolike_config.items()):
        # Check if the autolike has expired
        expiry_date_str = data.get("expiry_date")
        if expiry_date_str:
            expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
            if expiry_date <= current_date:
                game_name = data.get("game_name", "Unknown")
                del autolike_config[uid]
                save_json_file(AUTOLIKE_FILE, autolike_config)
                await context.bot.send_message(
                    chat_id=GROUP_CHAT_ID,
                    text=f"❌ Autolike for UID {uid} (Player: {game_name}) has expired on {expiry_date_str} and was removed."
                )
                continue

        region = data["region"]
        try:
            response_data = await make_api_request(region, uid)
            key_remaining = response_data.get("remain", "Unknown")
            if isinstance(key_remaining, str) and "/" in key_remaining:
                key_remaining = key_remaining.split("/")[0]

            if response_data.get("status") == 1:
                # Update player name if it's still "Unknown"
                if data.get("game_name") == "Unknown":
                    autolike_config[uid]["game_name"] = response_data.get("PlayerNickname", "Unknown")
                
                # Update autolike_config with like data
                autolike_config[uid]["last_like_date"] = current_date.strftime('%Y-%m-%d')
                autolike_config[uid]["last_like_count"] = response_data.get("LikesGivenByAPI", 0)
                save_json_file(AUTOLIKE_FILE, autolike_config)

                response_message = (
                    f"✅ Auto Like Processed Successfully for UID {uid}\n\n"
                    f"👤 Player: {autolike_config[uid].get('game_name', 'Unknown')}\n"
                    f"🆔 UID: {response_data.get('UID', uid)}\n"
                    f"🤡 Likes Before: {response_data.get('LikesbeforeCommand', 0)}\n"
                    f"📈 Likes Added: {response_data.get('LikesGivenByAPI', 0)}\n"
                    f"🗿 Total Likes Now: {response_data.get('LikesafterCommand', 0)}\n"
                )
            else:
                if response_data.get("status"==2):
                    response_message = (f"❌ Auto Like Failed for UID {uid}: Uid already recived max likes for today try again after 24hrs")
                else:
                    response_message = (f"❌ Auto Like Failed for UID {uid}:")

            await context.bot.send_message(
                chat_id=GROUP_CHAT_ID,
                text=response_message
            )
        except Exception as e:
            logger.error(f"Error in auto_like for UID {uid}: {e}")
            await context.bot.send_message(
                chat_id=GROUP_CHAT_ID,
                text=f"❌ Auto Like Error for UID {uid}: {str(e)}"
            )

# MAIN
async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Register commandskjn     
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("autolike", autolike_command))
    app.add_handler(CommandHandler("remove", remove_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Schedule autolike task
    app.job_queue.run_daily(
        auto_like,
        time=datetime.strptime("02:30:00", "%H:%M:%S").time(),
        days=(0, 1, 2, 3, 4, 5, 6)  # Every day
    )

    logger.info("Autolike Bot starting...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(main())
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        loop.close()