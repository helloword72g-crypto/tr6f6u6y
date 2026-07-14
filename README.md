# 🎮 BGMI UC & Free Fire Diamond Selling Telegram Bot

Professional Telegram bot — BGMI UC aur Free Fire Diamonds bechne ke liye. UPI payment
(QR code), coupon codes, admin approval panel — sab kuch built-in hai.

## ✨ Features

- 🛒 Product catalog (BGMI UC packages + Free Fire Diamond packages)
- 🎟️ Coupon code system (% discount, usage limit, min order)
- 📲 UPI payment — bot khud QR code generate karta hai
- 📸 Screenshot proof → Admin approve/reject buttons
- 📦 User apne orders track kar sakta hai (/start → "Mere Orders")
- 🛠️ Admin panel: products add/remove, coupons manage, broadcast, stats
- 🚀 Railway par ek click deploy

---

## 1️⃣ Telegram Bot Banao

1. Telegram me `@BotFather` ko message karo
2. `/newbot` bhejo, naam aur username do
3. Jo **token** milega usko save kar lo (jaise `123456:AAExxxx...`)

## 2️⃣ Apni Admin ID Nikalo

1. Telegram me `@userinfobot` ko message karo
2. Jo numeric ID milegi wahi tumhari `ADMIN_IDS` hai
3. Multiple admin chahiye toh comma se separate karo: `111,222,333`

## 3️⃣ Files Samjho

```
uc-ff-bot/
├── bot.py           -> Main bot code, saare handlers
├── database.py      -> SQLite database functions
├── keyboards.py      -> Telegram inline buttons
├── config.py         -> Environment variables load karta hai
├── requirements.txt   -> Python dependencies
├── Procfile           -> Railway ko batata hai kaise run karna hai
├── railway.json        -> Railway deploy settings
├── .env.example         -> Environment variables ka example
└── README.md
```

---

## 4️⃣ Local Test (Optional, Railway pe direct bhi jaa sakte ho)

```bash
pip install -r requirements.txt
cp .env.example .env
# .env file me apna BOT_TOKEN, ADMIN_IDS, UPI_ID daalo
python bot.py
```

---

## 5️⃣ Railway Par Deploy Kaise Karo

1. [railway.app](https://railway.app) par account banao (GitHub se login easy hai)
2. Is `uc-ff-bot` folder ko apne GitHub repo me push karo
   ```bash
   git init
   git add .
   git commit -m "BGMI UC / FF Diamond bot"
   git branch -M main
   git remote add origin <your-repo-url>
   git push -u origin main
   ```
3. Railway dashboard me **New Project → Deploy from GitHub Repo** choose karo
4. Apna repo select karo
5. Railway "Variables" tab me ye environment variables daalo:
   | Variable | Value |
   |---|---|
   | `BOT_TOKEN` | BotFather se mila token |
   | `ADMIN_IDS` | tumhari Telegram numeric id |
   | `UPI_ID` | tumhara UPI ID (e.g. `yourname@paytm`) |
   | `UPI_NAME` | jo naam payment me show hoga |
   | `STORE_NAME` | tumhare store ka naam |
   | `SUPPORT_USERNAME` | tumhara Telegram username (bina @) |
   | `CHANNEL_LINK` | (optional) tumhara channel link |
6. Railway apne aap `Procfile` detect kar lega aur `python bot.py` run karega
7. Deploy hote hi bot Telegram par live ho jayega — usse `/start` bhejo aur test karo 🎉

> ⚠️ **Important:** Railway ka default filesystem *ephemeral* hota hai — matlab redeploy
> karne par `bot.db` (SQLite database) reset ho sakta hai. Production ke liye:
> - Railway me **Volume** attach karo aur `DB_PATH` ko us volume ke path pe set karo, ya
> - PostgreSQL use karna chahte ho toh `database.py` ko update karna hoga (bol dena, wo bhi bana dunga)

---

## 6️⃣ Bot Kaise Use Hota Hai (Customer Side)

1. `/start` → Main menu aata hai
2. "BGMI UC" ya "Free Fire Diamonds" choose karo
3. Package select karo
4. Apna Game UID/Player ID bhejo
5. Coupon code ho toh apply karo, warna skip karo
6. Bot UPI QR code + amount dikhayega
7. Payment karke "Maine Payment Kar Diya" dabao
8. Payment ka screenshot bhejo
9. Admin verify karega → order "completed" ho jayega
10. Admin `/deliver` command se delivery confirm karega

## 7️⃣ Admin Commands (`/admin` bhejo pura list dekhne ke liye)

```
/addproduct BGMI|660 UC|750|Description
/removeproduct <id>
/listproducts

/addcoupon SAVE10|10|100|0        (code|discount%|max_uses|min_order)
/removecoupon SAVE10
/listcoupons

/orders                            -> pending verification orders
/deliver <order_id> <message>      -> user ko delivery confirm bhejta hai
/stats                             -> total users, orders, revenue
/broadcast <message>                -> sabhi users ko message
```

**Example:**
```
/addproduct BGMI|1800 UC|1950|Best Seller
/addcoupon WELCOME15|15|50|100
/deliver 12 Aapka 660 UC top up ho gaya hai, game check karo!
```

---

## 8️⃣ Payment Model — Important Samjho

Ye bot **manual UPI verification** model use karta hai (jo real me bahut safe aur common
hai UC/Diamond resellers ke liye):

1. User payment UPI se direct tumhare UPI ID par karta hai (bot sirf QR generate karta hai)
2. User screenshot bot ko bhejta hai
3. Tumhe (admin) notification milta hai screenshot ke saath Approve/Reject buttons
4. Tum apne UPI app me actual payment check karke Approve karte ho
5. Phir `/deliver` command se manually UC/Diamonds top-up karke confirm karte ho

Isme koi payment gateway fee nahi lagti, aur tumhara UPI ID direct customer ko milta hai.
Agar chaho toh future me Razorpay/Cashfree jaisa automatic payment gateway bhi integrate
kiya ja sakta hai — bata dena.

---

## 🔒 Security Tips

- `BOT_TOKEN` kabhi kisi ke saath share mat karo, na hi GitHub public repo me commit karo
- `.env` file ko `.gitignore` me daalo (upload nahi karna)
- Sirf apni real `ADMIN_IDS` daalo, warna koi aur tumhare products/coupons edit kar sakta hai

---

Made with ❤️ — koi aur feature chahiye (jaise auto payment gateway, referral system,
wallet system, multi-language) toh bata dena, add kar dunga.
