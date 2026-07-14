from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import SUPPORT_USERNAME, CHANNEL_LINK


def main_menu():
    rows = [
        [InlineKeyboardButton("🎮 BGMI UC Kharido", callback_data="menu_bgmi")],
        [InlineKeyboardButton("💎 Free Fire Diamonds Kharido", callback_data="menu_ff")],
        [InlineKeyboardButton("📦 Mere Orders", callback_data="menu_orders")],
        [InlineKeyboardButton("❓ Help / Support", callback_data="menu_help")],
    ]
    if CHANNEL_LINK:
        rows.append([InlineKeyboardButton("📢 Our Channel", url=CHANNEL_LINK)])
    return InlineKeyboardMarkup(rows)


def back_to_menu():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔙 Main Menu", callback_data="menu_home")]]
    )


def products_keyboard(products, game_key):
    rows = []
    for p in products:
        rows.append(
            [InlineKeyboardButton(f"{p['name']} — ₹{p['price']:.0f}", callback_data=f"pkg_{p['id']}")]
        )
    rows.append([InlineKeyboardButton("🔙 Main Menu", callback_data="menu_home")])
    return InlineKeyboardMarkup(rows)


def coupon_choice_keyboard():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎟️ Coupon Code Hai", callback_data="coupon_have")],
            [InlineKeyboardButton("➡️ Skip / Nahi Hai", callback_data="coupon_skip")],
            [InlineKeyboardButton("❌ Cancel Order", callback_data="cancel_order")],
        ]
    )


def payment_keyboard(order_id):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Maine Payment Kar Diya", callback_data=f"paid_{order_id}")],
            [InlineKeyboardButton("❌ Cancel Order", callback_data="cancel_order")],
        ]
    )


def admin_review_keyboard(order_id):
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Approve", callback_data=f"adm_appr_{order_id}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"adm_rej_{order_id}"),
            ]
        ]
    )


def support_keyboard():
    rows = [[InlineKeyboardButton("💬 Contact Support", url=f"https://t.me/{SUPPORT_USERNAME}")]]
    rows.append([InlineKeyboardButton("🔙 Main Menu", callback_data="menu_home")])
    return InlineKeyboardMarkup(rows)
