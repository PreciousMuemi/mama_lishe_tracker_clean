import os
import africastalking

africastalking.initialize(
    username=os.getenv("AT_USERNAME", "sandbox"),
    api_key=os.getenv("AT_API_KEY", "your_sandbox_key")
)

sms = africastalking.SMS
airtime = africastalking.Airtime


def send_sms(message: str, recipients: list[str]):
    """Send SMS to a list of phone numbers."""
    try:
        formatted = [normalize_phone(p) for p in recipients]
        response = sms.send(message, formatted)
        print(f"[SMS] Sent to {formatted}: {response}")
        return response
    except Exception as e:
        print(f"[SMS ERROR] {e}")
        return None


def send_airtime(phone_number: str, amount: str = "KES 5"):
    """Send airtime reward to vendor."""
    try:
        phone = normalize_phone(phone_number)
        response = airtime.send(phone_number=phone, amount=amount)
        print(f"[AIRTIME] Sent {amount} to {phone}: {response}")
        return response
    except Exception as e:
        print(f"[AIRTIME ERROR] {e}")
        return None


def notify_worker_credit(worker_phone: str, vendor_name: str, item_name: str, amount: float):
    """Tell a worker they have a credit recorded against them."""
    msg = (
        f"Habari! {vendor_name} ameandika deni yako ya "
        f"KES {amount:.0f} ({item_name}). "
        f"Tafadhali lipa siku ya mshahara. Asante!"
    )
    send_sms(msg, [worker_phone])


def send_payment_reminder(worker_phone: str, vendor_name: str, total_owed: float):
    """Remind a worker of outstanding debt."""
    msg = (
        f"Ukumbusho: Una deni ya KES {total_owed:.0f} "
        f"kwa {vendor_name}. "
        f"Tafadhali lipa leo. Asante!"
    )
    send_sms(msg, [worker_phone])


def send_daily_summary(vendor_phone: str, vendor_name: str, total_sales: int,
                        total_revenue: float, total_credit: float):
    """Send end-of-day summary SMS to vendor."""
    msg = (
        f"Muhtasari wa Leo - {vendor_name}:\n"
        f"Mauzo: {total_sales}\n"
        f"Mapato: KES {total_revenue:.0f}\n"
        f"Mkopo bado: KES {total_credit:.0f}\n"
        f"Hongera! Endelea vizuri."
    )
    send_sms(msg, [vendor_phone])


def normalize_phone(phone: str) -> str:
    """Convert 07xxxxxxxx to +2547xxxxxxxx."""
    phone = phone.strip().replace(" ", "")
    if phone.startswith("07") or phone.startswith("01"):
        return "+254" + phone[1:]
    if phone.startswith("7") or phone.startswith("1"):
        return "+254" + phone
    return phone
