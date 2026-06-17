"""
USSD Handler for Mama Lishe Tracker
------------------------------------
Africa's Talking sends cumulative 'text' joined by '*'.
e.g. text="1*2*3" means: user selected 1, then 2, then typed 3.

Responses:
  "CON ..." → continue session (show next menu)
  "END ..." → end session (final message)
"""

from datetime import date
from db import SessionLocal
from models import Vendor, Item, Sale, Payment, PaymentIntent
import sms_service
import requests
import os


# Default menu items seeded for every new vendor
DEFAULT_ITEMS = [
    ("Ugali", 30),
    ("Maharagwe", 20),
    ("Wali", 50),
    ("Nyama", 80),
    ("Chapati", 15),
]


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────

def handle(session_id: str, phone_number: str, text: str) -> str:
    db = SessionLocal()
    try:
        vendor = _get_or_create_vendor(db, phone_number)
        levels = text.split("*") if text else []
        if not vendor.is_onboarded:
            return _onboarding_flow(db, vendor, levels)
        return _route(db, vendor, levels)
    finally:
        db.close()


# ──────────────────────────────────────────────
# Router
# ──────────────────────────────────────────────

def _route(db, vendor: Vendor, levels: list) -> str:
    depth = len(levels)

    if depth == 0:
        return _main_menu()

    choice = levels[0]

    if choice == "1":
        return _log_sale(db, vendor, levels[1:])
    elif choice == "2":
        return _view_debts(db, vendor)
    elif choice == "3":
        return _send_reminders(db, vendor)
    elif choice == "4":
        return _daily_summary(db, vendor)
    elif choice == "5":
        return _pay_debt(db, vendor, levels[1:])
    else:
        return "END Chaguo si sahihi. Jaribu tena."


def _onboarding_flow(db, vendor: Vendor, levels: list) -> str:
    # Level 0: ask for name
    if len(levels) == 0:
        return "CON Karibu Mama Lishe Tracker!\nAndika jina lako:"

    name = levels[0].strip()
    if not name:
        return "END Jina si sahihi. Tafadhali piga tena uanze upya."

    # Level 1: confirm name and explain Bitcoin wallet
    if len(levels) == 1:
        return (
            f"CON Jina lako ni: {name}?\n"
            "Bitcoin wallet yako haina KYC, simu yako ndio wallet.\n"
            "1. Ndiyo\n"
            "2. Hapana"
        )

    confirm_name = levels[1].strip()
    if confirm_name != "1":
        return "END Sawa. Tafadhali piga tena kuanza onboarding upya."

    # Level 2: ask payment preference
    if len(levels) == 2:
        return (
            "CON Chagua namna unataka malipo:\n"
            "1. Bitcoin sats\n"
            "2. M-Pesa\n"
            "3. Both"
        )

    preference_choice = levels[2].strip()
    preference_map = {
        "1": "sats",
        "2": "mpesa",
        "3": "both",
    }
    if preference_choice not in preference_map:
        return "END Chaguo la malipo si sahihi. Tafadhali piga tena."

    # Level 3: save onboarding details and send welcome SMS
    cleaned_phone = normalize_phone(vendor.phone_number)
    lightning_address = f"{cleaned_phone}@machankura.com"

    vendor.name = name
    vendor.payment_preference = preference_map[preference_choice]
    vendor.lightning_address = lightning_address
    vendor.is_onboarded = True
    db.commit()

    sms_service.send_sms(
        (
            f"Karibu {vendor.name}! Wallet yako iko tayari. "
            f"Lightning address: {vendor.lightning_address}"
        ),
        [vendor.phone_number]
    )

    return (
        "END Hongera! Umefanikiwa kujiunga na Mama Lishe Tracker.\n"
        f"Lightning address yako ni {vendor.lightning_address}."
    )


# ──────────────────────────────────────────────
# MENU 0 — Main menu
# ──────────────────────────────────────────────

def _main_menu() -> str:
    return (
        "CON Karibu Mama Lishe Tracker!\n"
        "1. Rekodi Mauzo\n"
        "2. Angalia Madeni\n"
        "3. Tuma Ukumbusho\n"
        "4. Muhtasari wa Leo\n"
        "5. Lipa Deni"
    )


# ──────────────────────────────────────────────
# MENU 1 — Log Sale flow
# ──────────────────────────────────────────────

def _log_sale(db, vendor: Vendor, sub: list) -> str:
    items = db.query(Item).filter(Item.vendor_id == vendor.id).all()
    item_map = {str(i + 1): item for i, item in enumerate(items)}

    # Step 1 — show item list
    if len(sub) == 0:
        menu = "CON Chagua chakula:\n"
        for idx, item in enumerate(items, 1):
            menu += f"{idx}. {item.name} - KES {item.price:.0f}\n"
        return menu.strip()

    # Step 2 — item selected, ask quantity
    item_choice = sub[0]
    if item_choice not in item_map:
        return "END Chaguo si sahihi. Jaribu tena."
    selected_item = item_map[item_choice]

    if len(sub) == 1:
        return f"CON {selected_item.name} - KES {selected_item.price:.0f}\nIdadi ngapi?"

    # Step 3 — quantity entered, ask cash or credit
    qty_str = sub[1]
    if not qty_str.isdigit() or int(qty_str) < 1:
        return "END Idadi si sahihi. Jaribu tena."
    qty = int(qty_str)

    if len(sub) == 2:
        total = selected_item.price * qty
        return (
            f"CON {selected_item.name} x{qty} = KES {total:.0f}\n"
            f"Je, ni mkopo?\n"
            f"1. Ndiyo (Mkopo)\n"
            f"2. Hapana (Taslimu)"
        )

    # Step 4 — credit or cash?
    credit_choice = sub[2]
    qty = int(qty_str)
    total = selected_item.price * qty

    if credit_choice == "2":
        # Cash sale — save and done
        _save_sale(db, vendor, selected_item, qty, total, is_credit=False, worker_phone=None)
        _check_airtime_reward(db, vendor)
        return (
            f"END Imeandikwa! \n"
            f"{selected_item.name} x{qty} = KES {total:.0f}\n"
            f"Taslimu. Asante sana!"
        )

    elif credit_choice == "1":
        # Credit — need worker phone
        if len(sub) == 3:
            return "CON Weka nambari ya mfanyakazi:\n(Mfano: 0712345678)"

        worker_phone_raw = sub[3]
        worker_phone = sms_service.normalize_phone(worker_phone_raw)

        # Save credit sale
        _save_sale(db, vendor, selected_item, qty, total, is_credit=True, worker_phone=worker_phone)
        _check_airtime_reward(db, vendor)

        # Notify worker via SMS
        sms_service.notify_worker_credit(
            worker_phone=worker_phone,
            vendor_name=vendor.name,
            item_name=selected_item.name,
            amount=total
        )

        return (
            f"END Mkopo umerekodiwa!\n"
            f"{selected_item.name} x{qty} = KES {total:.0f}\n"
            f"Ujumbe umetumwa kwa mfanyakazi.\nAsante!"
        )

    return "END Chaguo si sahihi. Jaribu tena."


# ──────────────────────────────────────────────
# MENU 2 — View debts
# ──────────────────────────────────────────────

def _view_debts(db, vendor: Vendor) -> str:
    unpaid = (
        db.query(Sale)
        .filter(Sale.vendor_id == vendor.id, Sale.is_credit == True, Sale.is_paid == False)
        .all()
    )

    if not unpaid:
        return "END Hakuna madeni kwa sasa. Hongera!"

    # Aggregate by worker phone
    debts: dict[str, float] = {}
    for sale in unpaid:
        phone = sale.worker_phone or "Haijulikani"
        debts[phone] = debts.get(phone, 0) + sale.total_price

    msg = "END Madeni:\n"
    for phone, amount in debts.items():
        short = phone[-9:] if len(phone) > 9 else phone
        msg += f"...{short}: KES {amount:.0f}\n"

    total = sum(debts.values())
    msg += f"\nJumla: KES {total:.0f}"
    return msg.strip()


# ──────────────────────────────────────────────
# MENU 3 — Send reminders
# ──────────────────────────────────────────────

def _send_reminders(db, vendor: Vendor) -> str:
    unpaid = (
        db.query(Sale)
        .filter(Sale.vendor_id == vendor.id, Sale.is_credit == True, Sale.is_paid == False)
        .all()
    )

    if not unpaid:
        return "END Hakuna madeni. Hakuna ukumbusho wa kutuma."

    debts: dict[str, float] = {}
    for sale in unpaid:
        if sale.worker_phone:
            debts[sale.worker_phone] = debts.get(sale.worker_phone, 0) + sale.total_price

    for phone, amount in debts.items():
        sms_service.send_payment_reminder(
            worker_phone=phone,
            vendor_name=vendor.name,
            total_owed=amount
        )

    return f"END Ukumbusho umetumwa kwa wafanyakazi {len(debts)}. Asante!"


# ──────────────────────────────────────────────
# MENU 4 — Daily summary
# ──────────────────────────────────────────────

def _daily_summary(db, vendor: Vendor) -> str:
    today = date.today()
    today_sales = (
        db.query(Sale)
        .filter(Sale.vendor_id == vendor.id, Sale.sale_date == today)
        .all()
    )

    total_sales = len(today_sales)
    total_revenue = sum(s.total_price for s in today_sales if not s.is_credit)
    total_credit = sum(s.total_price for s in today_sales if s.is_credit)

    # Send SMS summary to vendor
    sms_service.send_daily_summary(
        vendor_phone=vendor.phone_number,
        vendor_name=vendor.name,
        total_sales=total_sales,
        total_revenue=total_revenue,
        total_credit=total_credit
    )

    return (
        f"END Muhtasari wa Leo:\n"
        f"Mauzo: {total_sales}\n"
        f"Mapato (Taslimu): KES {total_revenue:.0f}\n"
        f"Mkopo: KES {total_credit:.0f}\n"
        f"Jumla: KES {total_revenue + total_credit:.0f}\n"
        f"SMS imetumwa kwako. Asante!"
    )


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _get_or_create_vendor(db, phone_number: str) -> Vendor:
    phone = normalize_phone(phone_number)
    vendor = db.query(Vendor).filter(Vendor.phone_number == phone).first()

    if not vendor:
        vendor = Vendor(phone_number=phone)
        db.add(vendor)
        db.flush()  # get vendor.id

        # Seed default menu items
        for name, price in DEFAULT_ITEMS:
            db.add(Item(vendor_id=vendor.id, name=name, price=price))

        db.commit()
        db.refresh(vendor)

    return vendor


def _save_sale(db, vendor: Vendor, item: Item, qty: int, total: float,
               is_credit: bool, worker_phone) -> Sale:
    sale = Sale(
        vendor_id=vendor.id,
        item_id=item.id,
        quantity=qty,
        total_price=total,
        is_credit=is_credit,
        worker_phone=worker_phone,
        is_paid=False,
        sale_date=date.today()
    )
    db.add(sale)
    db.commit()
    return sale


def _check_airtime_reward(db, vendor: Vendor):
    """Reward vendor with KES 5 airtime every 10 sales today."""
    today = date.today()
    count = (
        db.query(Sale)
        .filter(Sale.vendor_id == vendor.id, Sale.sale_date == today)
        .count()
    )
    if count > 0 and count % 10 == 0:
        sms_service.send_airtime(vendor.phone_number, "KES 5")


def normalize_phone(phone: str) -> str:
    """Convert common Kenyan formats to 254XXXXXXXX (without +)."""
    cleaned = (phone or "").strip().replace(" ", "").replace("+", "")
    if cleaned.startswith("07") or cleaned.startswith("01"):
        return "254" + cleaned[1:]
    if cleaned.startswith("7") or cleaned.startswith("1"):
        return "254" + cleaned
    return cleaned
