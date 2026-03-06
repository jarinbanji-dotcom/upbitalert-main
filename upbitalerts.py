import time

import getcexlistings
from getcexlistings import token_symbol

ALERT_CHAT_ID = '945859539'  # e.g., '123456789'

API_ID = 38073577
API_HASH = "9cc605c61a1c5c136dde8ffd82827917"
ALERT_BOT_TOKEN = "8414741935:AAHrQxNw9iFHZxf-5syA6uG2lFyJzKVHQ_A"
SOURCE_CHANNEL = "@upbit_news"

"""
Multi-User Channel Monitor - User Account Based
Uses YOUR Telegram account + a bot for sending alerts
Users automatically register by messaging the bot

Setup:
1. pip install telethon python-telegram-bot python-dotenv --break-system-packages
2. Get API credentials from https://my.telegram.org/apps
3. Create a bot with @BotFather for sending alerts
4. Run script - enter phone/OTP when asked
5. Users message your bot with /start to subscribe
"""

from telethon import TelegramClient, events
import asyncio
import os
import json
from datetime import datetime, timezone
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes



PHONE_NUMBER = os.getenv('PHONE_NUMBER', '')  # Optional

USERS_FILE = 'subscribers.json'


# ============================================


class MultiUserMonitor:
    def __init__(self, api_id, api_hash, bot_token, phone=None):
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token
        self.phone = phone

        # User account client (monitors channel)
        self.client = TelegramClient('user_session', api_id, api_hash)

        # Bot application (sends alerts to users)
        self.bot_app = Application.builder().token(bot_token).build()

        self.subscribers = self.load_subscribers()
        self.bot_username = None

    def load_subscribers(self):
        """Load subscriber list"""
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_subscribers(self):
        """Save subscriber list"""
        with open(USERS_FILE, 'w') as f:
            json.dump(self.subscribers, f, indent=2)

    def add_subscriber(self, chat_id, username=None):
        """Add subscriber"""
        chat_id_str = str(chat_id)
        is_new = chat_id_str not in self.subscribers

        self.subscribers[chat_id_str] = {
            'username': username,
            'subscribed_at': datetime.now().isoformat(),
            'active': True
        }
        self.save_subscribers()
        return is_new

    def remove_subscriber(self, chat_id):
        """Remove subscriber"""
        chat_id_str = str(chat_id)
        if chat_id_str in self.subscribers:
            self.subscribers[chat_id_str]['active'] = False
            self.save_subscribers()
            return True
        return False

    def get_active_subscribers(self):
        """Get active subscribers"""
        return [chat_id for chat_id, data in self.subscribers.items()
                if data.get('active', True)]

    async def send_to_user(self, chat_id, text):
        """Send message to user via bot"""
        try:
            await self.bot_app.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode='HTML'
            )
            return True
        except Exception as e:
            print(f"Error sending to {chat_id}: {e}")
            return False

    async def broadcast_alert(self, text):
        """Send alert to all subscribers"""
        subscribers = self.get_active_subscribers()

        if not subscribers:
            print("⚠️  No active subscribers")
            return

        utc_now = datetime.now(timezone.utc)

        print("Current UTC time:", utc_now)


        print(f"📤 Broadcasting to {len(subscribers)} users...")

        success = 0
        for chat_id in subscribers:
            if await self.send_to_user(chat_id, text):
                success += 1
            await asyncio.sleep(0.05)  # Small delay to avoid rate limits

        print(f"✅ Sent to {success}/{len(subscribers)} users")

    async def setup_bot_commands(self):
        """Setup bot command handlers"""

        async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            chat_id = update.effective_chat.id
            username = update.effective_user.username

            is_new = self.add_subscriber(chat_id, username)

            if is_new:
                await update.message.reply_text(
                    f"✅ <b>Subscribed!</b>\n\n"
                    f"You'll now receive alerts from:\n"
                    f"<code>{SOURCE_CHANNEL}</code>\n\n"
                    f"👥 Total subscribers: {len(self.get_active_subscribers())}\n\n"
                    f"Commands:\n"
                    f"/start - Subscribe\n"
                    f"/stop - Unsubscribe\n"
                    f"/status - Check status",
                    parse_mode='HTML'
                )
                print(f"✅ New subscriber: {username or 'Unknown'} ({chat_id})")
            else:
                await update.message.reply_text(
                    f"✅ <b>Reactivated!</b>\n\n"
                    f"Monitoring: <code>{SOURCE_CHANNEL}</code>",
                    parse_mode='HTML'
                )

        async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            chat_id = update.effective_chat.id

            if self.remove_subscriber(chat_id):
                await update.message.reply_text(
                    "🔕 <b>Unsubscribed</b>\n\n"
                    "Send /start to subscribe again.",
                    parse_mode='HTML'
                )
                print(f"👋 User unsubscribed: {chat_id}")
            else:
                await update.message.reply_text("You're not subscribed.")

        async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            chat_id = str(update.effective_chat.id)

            if chat_id in self.subscribers and self.subscribers[chat_id].get('active'):
                await update.message.reply_text(
                    f"✅ <b>Active</b>\n\n"
                    f"📺 Monitoring: <code>{SOURCE_CHANNEL}</code>\n"
                    f"👥 Total users: {len(self.get_active_subscribers())}",
                    parse_mode='HTML'
                )
            else:
                await update.message.reply_text(
                    "❌ Not subscribed\n\nSend /start to subscribe.",
                    parse_mode='HTML'
                )

        self.bot_app.add_handler(CommandHandler("start", start_command))
        self.bot_app.add_handler(CommandHandler("stop", stop_command))
        self.bot_app.add_handler(CommandHandler("status", status_command))

        # Get bot username
        me = await self.bot_app.bot.get_me()
        self.bot_username = me.username

    async def start(self):
        """Start both the user client and bot"""
        print("=" * 70)
        print("Starting Multi-User Channel Monitor...")
        print("=" * 70)

        # Start user account client
        print("\n📱 Logging in to your Telegram account...")
        if self.phone:
            await self.client.start(phone=self.phone)
        else:
            await self.client.start()

        me = await self.client.get_me()
        print(f"✅ Logged in as: {me.first_name}")

        # Start bot
        print("\n🤖 Starting alert bot...")
        await self.bot_app.initialize()
        await self.bot_app.start()
        await self.setup_bot_commands()

        # Start bot polling in background
        asyncio.create_task(self.bot_app.updater.start_polling(allowed_updates=['message']))

        print(f"✅ Bot started: @{self.bot_username}")
        print(f"✅ Active subscribers: {len(self.get_active_subscribers())}")
        print("\n" + "=" * 70)

    async def monitor_channel(self, channel_identifier):
        """Monitor channel for new messages"""
        try:
            # Get channel
            channel = await self.client.get_entity(channel_identifier)
            channel_title = channel.title if hasattr(channel, 'title') else str(channel_identifier)

            print(f"\n✅ Monitoring: {channel_title}")
            print(f"✅ Channel: {channel_identifier}")
            print("=" * 70)
            print(f"\n💡 Tell users to message @{self.bot_username} with /start")
            print("🛑 Press Ctrl+C to stop\n")

            # Event handler for new messages
            @self.client.on(events.NewMessage(chats=channel))
            async def handler(event):
                message = event.message

                utc_now = datetime.now(timezone.utc)
                
                print("time at we get alert of upbit : ",utc_now)
                ticker=""

                st=time.time()

                msg=message.text

                start = msg.find("(")
                end = msg.find(")")

                if start != -1 and end != -1:
                    ticker=msg[start + 1:end].strip()
                print(msg)
                #pattern matching here
                if('신규 거래지원 안내' in msg and ticker!=''):
                    await getcexlistings.test(ticker)

                print("Current UTC time:", utc_now)

                en=time.time()
                print("time is ra : ",en-st)


                # Format timestamp - THIS IS THE CHANNEL MESSAGE TIME, NOT BOT SEND TIME
                msg_time = message.date  # When message was posted to channel
                time_12hr = msg_time.strftime('%I:%M %p')
                date_str = msg_time.strftime('%B %d, %Y')
                timestamp = msg_time.strftime('%Y-%m-%d %H:%M:%S UTC')

                print("message time is ",msg_time)


                # Build alert message
                alert = (
                    f"🔔 <b>New Message from {channel_title}</b>\n\n"
                    f"🕐 <b>Posted at:</b> {timestamp}\n"
                    f"📅 <b>Date:</b> {date_str}\n"
                )

                if message.text:
                    text = message.text[:3000] + "..." if len(message.text) > 3000 else message.text
                    alert += f"\n<b>Message:</b>\n{text}\n"

                if message.photo:
                    alert += "\n📸 <i>[Contains Photo]</i>"
                elif message.video:
                    alert += "\n🎥 <i>[Contains Video]</i>"
                elif message.document:
                    alert += "\n📄 <i>[Contains Document]</i>"

                alert += f"\n\n━━━━━━━━━━━━━━━━━━\n⏰ Channel Time: {timestamp}"

                # Broadcast to all subscribers
                await self.broadcast_alert(alert)

                print(f"✅ Alert sent | Channel posted at: {timestamp}")

            # Keep running
            await self.client.run_until_disconnected()

        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("\n💡 Troubleshooting:")
            print("   1. Make sure you're a member of the channel")
            print("   2. Check channel username is correct")
            print("   3. Try using channel ID instead of username")

            # List user's channels
            print("\n📋 Your channels:")
            dialogs = await self.client.get_dialogs()
            for dialog in dialogs:
                if dialog.is_channel:
                    username = f"@{dialog.entity.username}" if hasattr(dialog.entity,
                                                                       'username') and dialog.entity.username else "(no username)"
                    print(f"   • {dialog.title} - {username}")


async def main():
    """Main function"""

    # Validate config
    if API_ID == 'YOUR_API_ID' or API_HASH == 'YOUR_API_HASH':
        print("\n❌ ERROR: API credentials not set!")
        print("\n📝 Get them from: https://my.telegram.org/apps")
        return

    if ALERT_BOT_TOKEN == 'YOUR_BOT_TOKEN':
        print("\n❌ ERROR: Bot token not set!")
        print("\n📝 Create a bot with @BotFather")
        return

    if SOURCE_CHANNEL == '@your_channel':
        print("\n❌ ERROR: SOURCE_CHANNEL not set!")
        return

    # Create monitor
    monitor = MultiUserMonitor(
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=ALERT_BOT_TOKEN,
        phone=PHONE_NUMBER if PHONE_NUMBER else None
    )

    try:
        await monitor.start()
        await monitor.monitor_channel(SOURCE_CHANNEL)
    except KeyboardInterrupt:
        print("\n\n✅ Monitor stopped")
        print(f"📊 Total subscribers: {len(monitor.subscribers)}")
        print(f"👥 Active: {len(monitor.get_active_subscribers())}")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await monitor.client.disconnect()
        await monitor.bot_app.stop()
        await monitor.bot_app.shutdown()


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════╗
║      Multi-User Channel Monitor (Phone Authentication)   ║
║                                                           ║
║  • Uses your Telegram account to monitor channels        ║
║  • Bot sends alerts to subscribed users                  ║
║  • Users auto-register with /start command               ║
╚══════════════════════════════════════════════════════════╝
    """)

    asyncio.run(main())




"""


hello
Placing Spot Market Buy...
BIRB is listed on: {'Bybit', 'Bitget', 'Coinbase Exchange', 'KuCoin'}
Total time taken: 0.6793 seconds
Current UTC time: 2026-02-18 12:43:57.292096+00:00
time is ra :  0.6902220249176025
message time is  2026-02-18 12:43:57+00:00
Current UTC time: 2026-02-18 12:43:57.982396+00:00
📤 Broadcasting to 1 users...
Buy order response: {'retCode': 0, 'retMsg': 'OK', 'result': {'orderId': '2153210033238973440', 'orderLinkId': '2153210033238973441'}, 'retExtInfo': {}, 'time': 1771418638317}
Buy order time :  0.47380495071411133
Buy order time : 2026-02-18 12:43:58.159469+00:00
✅ Sent to 1/1 users
✅ Alert sent | Channel posted at: 2026-02-18 12:43:57 UTC
{'retCode': 0, 'retMsg': 'OK', 'result': {'nextPageCursor': '2153210033238973440%3A1771418638316%2C2153210033238973440%3A1771418638316', 'category': 'spot', 'list': [{'symbol': 'USDCUSDT', 'orderType': 'Market', 'orderLinkId': '2153210033238973441', 'slLimitPrice': '0', 'orderId': '2153210033238973440', 'stopOrderType': '', 'takeProfit': '0', 'smpType': 'None', 'rejectReason': 'EC_NoError', 'price': '0', 'orderIv': '', 'createdTime': '1771418638316', 'tpTriggerBy': '', 'positionIdx': 0, 'timeInForce': 'IOC', 'leavesValue': '0.006404', 'basePrice': '1.0003', 'updatedTime': '1771418638320', 'smpGroup': 0, 'tpLimitPrice': '0', 'trailingValue': '0', 'slTriggerBy': '', 'slippageToleranceType': 'UNKNOWN', 'placeType': '', 'cumExecQty': '8.99', 'reduceOnly': False, 'activationPrice': '0', 'qty': '9.000000', 'smpOrderId': '', 'parentOrderLinkId': '', 'extraFees': '{"TDS":{"extraFee":"0.0899","extraFeeRateE8":0,"feeCoin":"USDC","feeType":"TDS","subFeeType":"UNKNOWN"},"GST":{"extraFee":"0","extraFeeRateE8":0,"feeCoin":"USDT","feeType":"GST","subFeeType":"UNKNOWN"}}', 'cancelType': 'UNKNOWN', 'avgPrice': '1.0004', 'lastPriceOnCreated': '', 'orderStatus': 'Filled', 'cumExecValue': '8.993596', 'triggerDirection': 0, 'blockTradeId': '', 'cumFeeDetail': {'USDT': '0'}, 'isLeverage': '0', 'trailingPercentage': '0', 'side': 'Buy', 'triggerPrice': '0.0000', 'cumExecFee': '0', 'leavesQty': '0', 'closeOnTrigger': False, 'stopLoss': '0', 'marketUnit': 'quoteCoin', 'slippageTolerance': '', 'triggerBy': ''}]}, 'retExtInfo': {}, 'time': 1771418639387}
8.99
1.0004
8.8102
1.05042
1.05
Take profit time :  0.21862244606018066
Sell order time : 2026-02-18 12:43:59.379120+00:00


"""




