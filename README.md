# በኩር ባስ · Bekur Bus — ticket office system

A full ticket office web app for an intercity bus company on the Hosanna ⇄ Addis Ababa route. It runs in Amharic and English and uses the Ethiopian calendar and clock.

**▶ Live demo:** https://biruklopiso.github.io/bekur-bus/
Try it as admin `Ato Dawit` / `demo-admin`, or as a cashier `Selam`, `Hana` or `Meron` / `demo123`.

> The live demo is a browser-only copy of the app, so anyone can click through it. Its data stays in your own browser. The real system in this repo is Django + PostgreSQL. It was built for a real bus company and ran in production on a Linux VPS behind HTTPS. All company names, staff, branches and passengers here are demo data.

![Selling screen](docs/screenshots/sell.png)

## What it does

| Area | Features |
|---|---|
| **Selling** | 51-seat bus map with live seat state. Two daily departures with Ethiopian times (ከሌሊቱ 10:30 / ከጠዋቱ 4:00). The cashier types the paper receipt number, and the system refuses to reuse one. |
| **Payments** | Cash, or bank / mobile transfer that stays *pending* until staff confirm the money arrived. Each transfer reference can be used only once. |
| **Cancel & refund** | Any staff member can cancel. The refund amount is fixed and set by the admin, and every action is logged. |
| **Passenger lists** | Printable A4 PDF lists for every bus, rebuilt automatically after each sale or cancel. Branch PCs keep an offline copy for when the internet is down. |
| **Reports** | Daily cash, confirmed transfers, refunds and net income, broken down by branch and cashier. |
| **Admin** | Prices and refund amounts, a full activity log, user roles. Each user can change their own password. |
| **Language** | One tap switches between Amharic and English. Dates show in both the Ethiopian and Gregorian calendars. |
| **Mobile** | Responsive layout, used daily on phones by staff. |

<p>
<img src="docs/screenshots/report.png" width="62%" alt="Daily report">
<img src="docs/screenshots/mobile.png" width="30%" alt="Mobile view">
</p>

## Tech stack

- **Backend:** Python 3, Django 5.2 LTS, PostgreSQL
- **PDF:** ReportLab with Noto Sans Ethiopic, using mixed-script text rendering
- **Security:**
  - login required on every page
  - lockout after 5 failed logins
  - 12-hour sessions
  - role-based permissions
  - hidden admin URL
  - secrets kept in `.env`
  - database constraints so a seat can never be double-booked
- **Deployment:** Ubuntu 24.04 VPS with gunicorn (systemd), nginx, Let's Encrypt HTTPS and a ufw firewall
- **Operations:** nightly `pg_dump` backups (restore tested); a token-protected sync endpoint that zips the PDFs to branch PCs; optional Telegram delivery of passenger lists (off unless configured)

## Architecture

```
 Staff phones / PCs ──HTTPS──► nginx ──► gunicorn ──► Django ──► PostgreSQL
                                                          │
                              sale / cancel signal ──► PDF passenger lists
                                                          │
          Branch PC (scheduled task) ◄── /sync zip ───────┘   nightly pg_dump ► backups
```

## Project layout

```
config/            settings (env-driven), urls
tickets/
  models.py        Route, Departure, Ticket, Profile, ActivityLog + DB constraints
  views.py         selling, payments, cancel/refund, reports, admin, sync
  pdf.py           A4 passenger list (Amharic + English)
  ethiopian.py     Ethiopian calendar & time
  i18n.py          Amharic / English dictionary, {% tr %} tag
  signals.py       rebuild PDFs after each committed change
  management/      load_initial_data, send_telegram_lists
deploy/            DEPLOY.md, systemd unit, nginx site, backup scripts
docs/              GitHub Pages live demo
```

## Run it locally

```bash
git clone https://github.com/BIRUKLOPISO/bekur-bus.git
cd bekur-bus
python -m venv venv && venv\Scripts\activate      # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                            # then fill in DB settings and SECRET_KEY
python manage.py migrate
python manage.py load_initial_data                # prints the demo user passwords
python manage.py runserver
```

Server setup is described step by step in [`deploy/DEPLOY.md`](deploy/DEPLOY.md).

---

Built by **Biruk Lopiso Adore · Icon Solutions** — electrical engineer and Python developer.
GitHub: [@BIRUKLOPISO](https://github.com/BIRUKLOPISO)
