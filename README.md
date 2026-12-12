# Chama Manager

A full-stack Django web application for managing Kenyan savings groups (**chamas**), automating monthly contributions via the **Safaricom M-Pesa Daraja API (STK Push)**, and tracking member loans with role-based permissions.

**Live Application:** [https://maiyo.pythonanywhere.com](https://maiyo.pythonanywhere.com)

## Key Features

- **Role-Based Access Control (Separation of Duties):**
  - **System Admin (`is_superuser`):** Creates new chama groups and manages system records.
  - **General Admin (`ADMIN`):** Edits chama details and assigns member/treasurer roles.
  - **Treasurer (`TREASURER`):** Reviews loan requests and approves, rejects, or marks loans as repaid.
  - **Member (`MEMBER`):** Joins chamas, pays monthly contributions via M-Pesa, and requests loans.
- **M-Pesa Daraja STK Push Integration:**
  - Caches Daraja OAuth access tokens (50 minutes) to prevent API rate-limiting.
  - Processes payment confirmations via a CSRF-exempt webhook (`/mpesa/callback/`).
  - Actively queries Safaricom STK Status after 12 seconds and stops frontend polling at 45 seconds if cancelled.
  - Automatically cleans up abandoned `PENDING` transactions older than 5 minutes.
- **Monthly Compliance Tracking:** Real-time `Paid` vs. `Due` status badges for the current month based on each chama's monthly target.
- **Automated Loan Management:** Automatically calculates `total_due` using the chama's configured interest rate.
- **Profile & Identity Validation:** Enforces Kenyan phone numbers (`2547XXXXXXXX` / `2541XXXXXXXX`) and 7–8 digit National ID numbers, editable from the user profile page.
- **Responsive UI:** Mobile-friendly Bootstrap 5 interface designed for both portrait phone screens and desktop browsers.

## Tech Stack

- **Backend:** Python, Django (MVT Architecture)
- **Frontend:** Django Templates, Bootstrap 5, Bootstrap Icons, Vanilla JavaScript
- **Payments:** Safaricom M-Pesa Daraja API (OAuth, STK Push, STK Query, Callbacks)
- **Database:** MySQL (local development via XAMPP & `pymysql`) / SQLite (production on PythonAnywhere)
- **Hosting & Version Control:** PythonAnywhere, Git & GitHub

## Local Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/NoelKiprono/Chama_manager.git
   cd Chama_manager
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Mac/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Create a `.env` file in the root directory (next to `manage.py`) using `.env.example` as a guide:
   ```env
   SECRET_KEY=your-django-secret-key
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000

   # Leave blank for SQLite, or set for local XAMPP MySQL:
   # DATABASE_URL=mysql://root:@127.0.0.1:3306/chama_db

   MPESA_CONSUMER_KEY=your_daraja_consumer_key
   MPESA_CONSUMER_SECRET=your_daraja_consumer_secret
   MPESA_SHORTCODE=174379
   MPESA_PASSKEY=bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919
   MPESA_CALLBACK_URL=https://your-ngrok-url.ngrok-free.app/mpesa/callback/
   ```

5. **Run migrations and create an admin user:**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Run the server (and `ngrok` for live M-Pesa callbacks):**
   ```bash
   python manage.py runserver
   # In a second terminal:
   ngrok http 8000
   ```

## Running Tests

```bash
python manage.py test
```

## Security Note

All API credentials, secret keys, and local database files (`.env`, `db.sqlite3`) are excluded from version control via `.gitignore`.
