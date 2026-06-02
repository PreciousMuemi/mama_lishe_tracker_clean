# 🍲 Mama Lishe Tracker

A USSD + SMS system for informal food vendors on construction sites in Kenya.
Built with Python (Flask) + Africa's Talking APIs.

---

## Setup

### macOS / Linux

```bash
# 1. Clone / enter project
cd mama_lishe

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your AT sandbox API key to .env
#    Get it from: https://account.africastalking.com/auth/register
AT_USERNAME=sandbox
AT_API_KEY=your_key_here

# 5. Run the app
python app.py
```

### Windows (PowerShell)

```powershell
# 1. Clone / enter project
cd mama_lishe

# 2. Create virtual environment
py -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Add your AT sandbox API key to .env
#    Get it from: https://account.africastalking.com/auth/register
# AT_USERNAME=sandbox
# AT_API_KEY=your_key_here

# 5. Run the app
python app.py
```

---

## Testing with AT Sandbox + ngrok

```bash
# In a second terminal, expose your local server
ngrok http 5000

# Copy the https URL from ngrok output e.g.
# https://abc123.ngrok.io
```

Then in the AT Sandbox dashboard:

1. Go to **USSD → Create Channel**
2. Set callback URL to: `https://sternal-liam-overlightly.ngrok-free.dev/ussd`
3. Open the **Simulator** tab
4. Dial your USSD code e.g. `*384*59627#`

---

## USSD Flow

```
Dial *384*59627#

Main Menu:
  1. Rekodi Mauzo      → Log a food sale
  2. Angalia Madeni    → View unpaid credit
  3. Tuma Ukumbusho   → SMS reminders to debtors
  4. Muhtasari wa Leo → Today's summary (+ SMS)

Log Sale Flow:
  Select item → Enter quantity → Cash or Credit?
  If credit → Enter worker phone → SMS sent to worker
```

---

## Project Structure

```
mama_lishe/
├── app.py            # Flask app + USSD route
├── ussd_handler.py   # All USSD menu logic
├── models.py         # SQLAlchemy ORM models
├── db.py             # DB init and session
├── sms_service.py    # AT SMS + Airtime helpers
├── requirements.txt
├── .env              # API credentials (never commit this)
└── README.md
```

---

## APIs Used

| API     | Purpose                                          |
| ------- | ------------------------------------------------ |
| USSD    | Main interface — works on any phone, no internet |
| SMS     | Worker credit alerts + vendor daily summary      |
| Airtime | Reward vendor with KES 5 every 10 sales          |

---

## Demo Script (Hackathon Day)

1. Dial the USSD code → Main menu appears
2. Select **1** (Log Sale) → Choose Ugali x2 → Cash → `END Imeandikwa!`
3. Select **1** again → Chapati x1 → Credit → Enter worker number → SMS fires
4. Select **2** → See debt owed by worker
5. Select **3** → Reminders sent to all debtors
6. Select **4** → Summary shown + SMS delivered to vendor

---

## Deployment (Docker / Heroku)

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t mama-lishe .
docker run -p 5000:5000 --env-file .env mama-lishe
```
