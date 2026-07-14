"""
BGMI UC / Free Fire Diamond selling Telegram Bot
--------------------------------------------------
- Product catalog (BGMI UC + FF Diamonds)
- Coupon code system
- UPI payment with auto-generated QR code
- Screenshot proof -> Admin approval flow
- Admin panel (add/remove products, coupons, view orders, broadcast, stats)

Run locally:  python bot.py
Deploy:       Railway (see README.md)
"""
import io
import logging

import qrcode
from telegram import Update, InputFile
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

import config
import database as db
import keyboards as kb

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
ASK_UID, ASK_COUPON_CODE, WAIT_SCREENSHOT = range(3)

GAME_LABELS = {"BGMI": "BGMI", "FREEFIRE": "Free Fire"}


def is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS


# ---------------------------------------------------------------------------
# USER FACING HANDLERS
# ---------------------------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.add_user(user.id, user.username)
    text = (
        f"👋 Namaste *{user.first_name}*!\n\n"
        f"Welcome to *{config.STORE_NAME}* 🎮💎\n\n"
        "Yahan aapko milega:\n"
        "✅ Instant BGMI UC\n"
        "✅ Instant Free Fire Diamonds\n"
        "✅ Sabse sasta rate\n"
        "✅ 100% Safe UPI Payment\n"
        "✅ Coupon codes ke saath extra discount\n\n"
        "Neeche se option choose karo 👇"
    )
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.main_menu()
        )
    else:
        await update.message.reply_text(
            text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.main_menu()
        )


async def home_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await start(update, context)


async def show_products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    game = "BGMI" if query.data == "menu_bgmi" else "FREEFIRE"
    products = db.get_products(game)
    if not products:
        await query.edit_message_text(
            "Abhi is game ke products available nahi hain. Baad me try karo!",
            reply_markup=kb.back_to_menu(),
        )
        return
    label = GAME_LABELS[game]
    await query.edit_message_text(
        f"🛒 *{label} Packages*\n\nApna package choose karo:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.products_keyboard(products, game),
    )


async def show_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    orders = db.get_user_orders(update.effective_user.id)
    if not orders:
        await query.edit_message_text(
            "Aapne abhi tak koi order nahi kiya hai.", reply_markup=kb.back_to_menu()
        )
        return
    lines = ["📦 *Aapke Recent Orders:*\n"]
    status_emoji = {
        "pending_uid": "⏳ UID pending",
        "pending_coupon": "⏳ Coupon step",
        "pending_payment": "⏳ Payment pending",
        "pending_approval": "🕐 Verification pending",
        "completed": "✅ Delivered",
        "rejected": "❌ Rejected",
        "cancelled": "🚫 Cancelled",
    }
    for o in orders:
        lines.append(
            f"Order #{o['id']} — {o['product_name']} — ₹{o['final_amount']:.0f} — "
            f"{status_emoji.get(o['status'], o['status'])}"
        )
    await query.edit_message_text(
        "\n".join(lines), parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back_to_menu()
    )


async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "❓ *Help & Support*\n\n"
        "1️⃣ Game choose karo (BGMI / Free Fire)\n"
        "2️⃣ Package choose karo\n"
        "3️⃣ Apna Player UID daalo\n"
        "4️⃣ Coupon code ho toh apply karo\n"
        "5️⃣ UPI se payment karo aur screenshot bhejo\n"
        "6️⃣ Admin verify karega aur order deliver ho jayega 🎉\n\n"
        "Koi problem ho toh support pe contact karo 👇"
    )
    await query.edit_message_text(
        text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.support_keyboard()
    )


# ---------------------------------------------------------------------------
# ORDER FLOW (ConversationHandler)
# ---------------------------------------------------------------------------
async def pkg_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    product_id = int(query.data.split("_")[1])
    product = db.get_product(product_id)
    if not product:
        await query.edit_message_text("Ye product available nahi hai.", reply_markup=kb.back_to_menu())
        return ConversationHandler.END

    context.user_data["product"] = dict(product)
    await query.edit_message_text(
        f"✅ Selected: *{product['name']}* — ₹{product['price']:.0f}\n\n"
        "🎮 Ab apna *Game Player UID / ID* bhejo.\n"
        "(BGMI: Character ID | Free Fire: Player ID)\n\n"
        "Cancel karne ke liye /cancel bhejo.",
        parse_mode=ParseMode.MARKDOWN,
    )
    return ASK_UID


async def uid_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.text.strip()
    if not uid or len(uid) < 3:
        await update.message.reply_text("⚠️ Sahi UID bhejo (kam se kam 3 characters).")
        return ASK_UID

    context.user_data["game_uid"] = uid
    await update.message.reply_text(
        "🎟️ Kya aapke paas koi *coupon code* hai?",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.coupon_choice_keyboard(),
    )
    return ASK_COUPON_CODE


async def coupon_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "coupon_skip":
        return await finalize_order(update, context, coupon_code=None)
    await query.edit_message_text("🎟️ Coupon code type karke bhejo:")
    return ASK_COUPON_CODE


async def coupon_text_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip().upper()
    return await finalize_order(update, context, coupon_code=code, message=update.message)


async def finalize_order(update: Update, context: ContextTypes.DEFAULT_TYPE, coupon_code=None, message=None):
    product = context.user_data.get("product")
    if not product:
        target = message or update.effective_message
        await target.reply_text("Kuch galat ho gaya, dobara /start karo.")
        return ConversationHandler.END

    base_amount = product["price"]
    final_amount = base_amount
    coupon_note = ""

    if coupon_code:
        coupon = db.get_coupon(coupon_code)
        valid = True
        reason = ""
        if not coupon:
            valid = False
            reason = "Ye coupon code valid nahi hai."
        elif coupon["max_uses"] and coupon["used_count"] >= coupon["max_uses"]:
            valid = False
            reason = "Ye coupon code ki limit khatam ho chuki hai."
        elif base_amount < coupon["min_order"]:
            valid = False
            reason = f"Is coupon ke liye minimum order ₹{coupon['min_order']:.0f} ka hona chahiye."

        if not valid:
            target = message or update.effective_message
            await target.reply_text(
                f"❌ {reason}\n\nDobara try karo ya skip karo:",
                reply_markup=kb.coupon_choice_keyboard(),
            )
            return ASK_COUPON_CODE

        discount = base_amount * (coupon["discount_percent"] / 100)
        final_amount = round(base_amount - discount, 2)
        coupon_note = f"\n🎟️ Coupon *{coupon_code}* applied: -{coupon['discount_percent']:.0f}% (₹{discount:.0f} off)"
        context.user_data["coupon_code"] = coupon_code

    user = update.effective_user
    order_id = db.create_order(
        user.id, user.username, product["id"], product["name"], product["game"], base_amount
    )
    db.update_order(order_id, final_amount=final_amount, coupon_code=coupon_code, status="pending_payment")
    if coupon_code:
        db.increment_coupon_usage(coupon_code)

    context.user_data["order_id"] = order_id

    # Generate UPI QR code
    upi_link = (
        f"upi://pay?pa={config.UPI_ID}&pn={config.UPI_NAME.replace(' ', '%20')}"
        f"&am={final_amount:.2f}&cu=INR&tn=Order{order_id}"
    )
    qr_img = qrcode.make(upi_link)
    bio = io.BytesIO()
    qr_img.save(bio, "PNG")
    bio.seek(0)

    caption = (
        f"💰 *Order #{order_id} Summary*\n\n"
        f"📦 Product: {product['name']}\n"
        f"🆔 UID: `{context.user_data['game_uid']}`\n"
        f"💵 Amount: ₹{base_amount:.0f}"
        f"{coupon_note}\n"
        f"➡️ *Total Pay: ₹{final_amount:.0f}*\n\n"
        f"📲 UPI ID: `{config.UPI_ID}`\n"
        f"👤 Name: {config.UPI_NAME}\n\n"
        "QR scan karke ya UPI ID se payment karo, phir neeche 'Maine Payment Kar Diya' dabao "
        "aur payment ka screenshot bhejo."
    )

    target = message or update.effective_message
    await target.reply_photo(
        photo=InputFile(bio, filename="payment_qr.png"),
        caption=caption,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.payment_keyboard(order_id),
    )
    return ConversationHandler.END


async def paid_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    order_id = int(query.data.split("_")[1])
    order = db.get_order(order_id)
    if not order or order["user_id"] != update.effective_user.id:
        await query.edit_message_caption(caption="Order nahi mila.")
        return ConversationHandler.END

    context.user_data["order_id"] = order_id
    await query.message.reply_text(
        "📸 Payment ka *screenshot bhejo* (photo ke roop me).",
        parse_mode=ParseMode.MARKDOWN,
    )
    return WAIT_SCREENSHOT


async def screenshot_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    order_id = context.user_data.get("order_id")
    if not order_id:
        await update.message.reply_text("Order nahi mila, dobara /start karo.")
        return ConversationHandler.END

    photo = update.message.photo[-1]
    db.update_order(order_id, screenshot_file_id=photo.file_id, status="pending_approval")
    order = db.get_order(order_id)

    await update.message.reply_text(
        "✅ Screenshot receive ho gaya! Admin verify karega, thodi der wait karo. "
        "Verify hote hi aapko yahin message aa jayega. 🙏"
    )

    # Notify all admins
    caption = (
        f"🆕 *New Order Verification Request*\n\n"
        f"Order #{order['id']}\n"
        f"User: @{order['username'] or 'N/A'} (id: {order['user_id']})\n"
        f"Product: {order['product_name']}\n"
        f"UID: `{context.user_data.get('game_uid', 'N/A')}`\n"
        f"Amount: ₹{order['final_amount']:.0f}\n"
        f"Coupon: {order['coupon_code'] or '-'}"
    )
    for admin_id in config.ADMIN_IDS:
        try:
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=photo.file_id,
                caption=caption,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb.admin_review_keyboard(order_id),
            )
        except Exception as e:
            logger.warning(f"Could not notify admin {admin_id}: {e}")

    return ConversationHandler.END


async def cancel_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    order_id = context.user_data.get("order_id")
    if order_id:
        db.update_order(order_id, status="cancelled")
    context.user_data.clear()
    await query.edit_message_text("🚫 Order cancel ho gaya.")
    await start(update, context)
    return ConversationHandler.END


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    order_id = context.user_data.get("order_id")
    if order_id:
        db.update_order(order_id, status="cancelled")
    context.user_data.clear()
    await update.message.reply_text("🚫 Order cancel ho gaya. /start karke dobara try karo.")
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# ADMIN HANDLERS
# ---------------------------------------------------------------------------
async def admin_review(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("Sirf admin ke liye!", show_alert=True)
        return
    await query.answer()

    action, order_id = query.data.split("_")[1], int(query.data.split("_")[2])
    order = db.get_order(order_id)
    if not order:
        await query.edit_message_caption(caption="Order nahi mila.")
        return

    if action == "appr":
        db.update_order(order_id, status="completed")
        await query.edit_message_caption(
            caption=(query.message.caption or "") + "\n\n✅ *APPROVED*",
            parse_mode=ParseMode.MARKDOWN,
        )
        try:
            await context.bot.send_message(
                order["user_id"],
                f"🎉 Order #{order_id} ka payment *verify* ho gaya hai!\n"
                f"Aapka {order['product_name']} jald hi deliver kar diya jayega. Shukriya! 🙏",
                parse_mode=ParseMode.MARKDOWN,
            )
        except Exception as e:
            logger.warning(f"Could not notify user: {e}")
    elif action == "rej":
        db.update_order(order_id, status="rejected")
        await query.edit_message_caption(
            caption=(query.message.caption or "") + "\n\n❌ *REJECTED*",
            parse_mode=ParseMode.MARKDOWN,
        )
        try:
            await context.bot.send_message(
                order["user_id"],
                f"❌ Order #{order_id} ka payment verify nahi ho paya. "
                f"Support se contact karo: @{config.SUPPORT_USERNAME}",
            )
        except Exception as e:
            logger.warning(f"Could not notify user: {e}")


async def deliver_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/deliver <order_id> <message>  -> sends delivery confirmation/details to buyer"""
    if not is_admin(update.effective_user.id):
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /deliver <order_id> <message>")
        return
    order_id = int(context.args[0])
    message_text = " ".join(context.args[1:])
    order = db.get_order(order_id)
    if not order:
        await update.message.reply_text("Order nahi mila.")
        return
    try:
        await context.bot.send_message(
            order["user_id"],
            f"📦 *Order #{order_id} Delivered!*\n\n{message_text}",
            parse_mode=ParseMode.MARKDOWN,
        )
        await update.message.reply_text("✅ Delivery message user ko bhej diya gaya.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")


async def addproduct_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/addproduct BGMI|660 UC|750|Description"""
    if not is_admin(update.effective_user.id):
        return
    try:
        raw = update.message.text.split(" ", 1)[1]
        game, name, price, *desc = raw.split("|")
        game = game.strip().upper()
        name = name.strip()
        price = float(price.strip())
        description = desc[0].strip() if desc else ""
        pid = db.add_product(game, name, price, description)
        await update.message.reply_text(f"✅ Product added! ID: {pid}")
    except Exception:
        await update.message.reply_text(
            "❌ Format galat hai.\nUsage:\n/addproduct BGMI|660 UC|750|Description"
        )


async def removeproduct_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: /removeproduct <id>")
        return
    db.remove_product(int(context.args[0]))
    await update.message.reply_text("✅ Product removed.")


async def listproducts_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    products = db.list_all_products()
    if not products:
        await update.message.reply_text("Koi product nahi hai.")
        return
    lines = [f"#{p['id']} [{p['game']}] {p['name']} — ₹{p['price']:.0f}" for p in products]
    await update.message.reply_text("\n".join(lines))


async def addcoupon_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/addcoupon SAVE10|10|0|0   -> code|discount%|max_uses(0=unlimited)|min_order"""
    if not is_admin(update.effective_user.id):
        return
    try:
        raw = update.message.text.split(" ", 1)[1]
        parts = [p.strip() for p in raw.split("|")]
        code = parts[0]
        discount = float(parts[1])
        max_uses = int(parts[2]) if len(parts) > 2 else 0
        min_order = float(parts[3]) if len(parts) > 3 else 0
        db.add_coupon(code, discount, max_uses, min_order)
        await update.message.reply_text(f"✅ Coupon '{code.upper()}' added/updated.")
    except Exception:
        await update.message.reply_text(
            "❌ Format galat hai.\nUsage:\n/addcoupon SAVE10|10|0|0\n(code|discount%|max_uses|min_order)"
        )


async def removecoupon_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: /removecoupon <code>")
        return
    db.remove_coupon(context.args[0])
    await update.message.reply_text("✅ Coupon removed.")


async def listcoupons_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    coupons = db.list_coupons()
    if not coupons:
        await update.message.reply_text("Koi coupon nahi hai.")
        return
    lines = [
        f"{c['code']} — {c['discount_percent']:.0f}% off — used {c['used_count']}/"
        f"{c['max_uses'] if c['max_uses'] else '∞'} — min order ₹{c['min_order']:.0f}"
        for c in coupons
    ]
    await update.message.reply_text("\n".join(lines))


async def orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    pending = db.get_pending_orders()
    if not pending:
        await update.message.reply_text("Koi pending order nahi hai. 🎉")
        return
    lines = ["🕐 *Pending Orders (verification required):*\n"]
    for o in pending:
        lines.append(
            f"#{o['id']} — {o['product_name']} — ₹{o['final_amount']:.0f} — "
            f"@{o['username'] or o['user_id']}"
        )
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    s = db.stats()
    text = (
        "📊 *Store Stats*\n\n"
        f"👥 Total Users: {db.total_users()}\n"
        f"🧾 Total Orders: {s['total_orders']}\n"
        f"✅ Completed: {s['completed']}\n"
        f"🕐 Pending Approval: {s['pending']}\n"
        f"💰 Total Revenue: ₹{s['revenue']:.0f}"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return
    message_text = update.message.text.split(" ", 1)[1]
    user_ids = db.all_user_ids()
    sent, failed = 0, 0
    await update.message.reply_text(f"📢 Broadcasting to {len(user_ids)} users...")
    for uid in user_ids:
        try:
            await context.bot.send_message(uid, message_text)
            sent += 1
        except Exception:
            failed += 1
    await update.message.reply_text(f"✅ Done. Sent: {sent}, Failed: {failed}")


async def admin_help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    text = (
        "🛠️ *Admin Commands*\n\n"
        "/addproduct GAME|Name|Price|Description — naya product add karo\n"
        "  Example: /addproduct BGMI|660 UC|750|Best Value\n"
        "/removeproduct <id> — product hatao\n"
        "/listproducts — sab products dekho\n\n"
        "/addcoupon CODE|discount%|max_uses|min_order — coupon add karo\n"
        "  Example: /addcoupon SAVE10|10|100|0\n"
        "/removecoupon <code>\n"
        "/listcoupons\n\n"
        "/orders — pending verification orders\n"
        "/deliver <order_id> <message> — delivery confirm karo\n"
        "/stats — store stats\n"
        "/broadcast <message> — sabko message bhejo"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


# ---------------------------------------------------------------------------
# MISC
# ---------------------------------------------------------------------------
async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Samajh nahi aaya 🤔 /start karke menu se options choose karo."
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Exception while handling an update:", exc_info=context.error)


def main():
    if not config.BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment variable set nahi hai! .env ya Railway variables check karo.")

    db.init_db()

    app: Application = ApplicationBuilder().token(config.BOT_TOKEN).build()

    # Order flow conversation
    order_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(pkg_selected, pattern=r"^pkg_\d+$")],
        states={
            ASK_UID: [MessageHandler(filters.TEXT & ~filters.COMMAND, uid_received)],
            ASK_COUPON_CODE: [
                CallbackQueryHandler(coupon_choice, pattern=r"^coupon_(have|skip)$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, coupon_text_received),
            ],
            WAIT_SCREENSHOT: [MessageHandler(filters.PHOTO, screenshot_received)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_command),
            CallbackQueryHandler(cancel_order_callback, pattern="^cancel_order$"),
        ],
        per_message=False,
    )

    # Paid button also needs to lead into WAIT_SCREENSHOT state, handle separately
    paid_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(paid_button, pattern=r"^paid_\d+$")],
        states={
            WAIT_SCREENSHOT: [MessageHandler(filters.PHOTO, screenshot_received)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_command),
            CallbackQueryHandler(cancel_order_callback, pattern="^cancel_order$"),
        ],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(order_conv)
    app.add_handler(paid_conv)

    app.add_handler(CallbackQueryHandler(home_callback, pattern="^menu_home$"))
    app.add_handler(CallbackQueryHandler(show_products, pattern="^menu_(bgmi|ff)$"))
    app.add_handler(CallbackQueryHandler(show_orders, pattern="^menu_orders$"))
    app.add_handler(CallbackQueryHandler(show_help, pattern="^menu_help$"))
    app.add_handler(CallbackQueryHandler(cancel_order_callback, pattern="^cancel_order$"))
    app.add_handler(CallbackQueryHandler(admin_review, pattern=r"^adm_(appr|rej)_\d+$"))

    # Admin commands
    app.add_handler(CommandHandler("admin", admin_help_command))
    app.add_handler(CommandHandler("addproduct", addproduct_command))
    app.add_handler(CommandHandler("removeproduct", removeproduct_command))
    app.add_handler(CommandHandler("listproducts", listproducts_command))
    app.add_handler(CommandHandler("addcoupon", addcoupon_command))
    app.add_handler(CommandHandler("removecoupon", removecoupon_command))
    app.add_handler(CommandHandler("listcoupons", listcoupons_command))
    app.add_handler(CommandHandler("orders", orders_command))
    app.add_handler(CommandHandler("deliver", deliver_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))

    app.add_handler(MessageHandler(filters.ALL, unknown_message))

    app.add_error_handler(error_handler)

    logger.info("Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
