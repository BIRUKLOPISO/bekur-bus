# Putting Bekur Bus online

Follow the steps in order. Commands in boxes are typed on the **server**
(after step 2), unless the step says **Git Bash** or **branch PC**.
Replace everything in CAPITALS (YOUR-DOMAIN, SERVER-IP, passwords) with your own values.

---

## 1. Buy a server and a domain

- **Server (VPS):** Ubuntu **24.04**, 1–2 CPU, 2 GB RAM, 20 GB+ disk. Turn on the
  provider's **automatic backups / snapshots** if offered (this is your off-site copy).
- **Domain:** for example `bekurbus.com`. In the domain's DNS settings, add an
  **A record**: name `@`, value = **SERVER-IP**. (It can take up to an hour to work.)

## 2. Connect to the server (Git Bash on your computer)

```
ssh root@SERVER-IP
```
Type `yes` the first time, then the root password from the provider.

## 3. Basic security and a user for the app

```
apt update && apt upgrade -y
adduser bekur
usermod -aG sudo bekur
chmod 755 /home/bekur
ufw allow OpenSSH
ufw allow "Nginx Full"
ufw enable
```
(Ubuntu installs security updates automatically every day.)

## 4. Install the software

```
apt install -y python3-venv python3-pip postgresql nginx certbot python3-certbot-nginx git
```

## 5. Create the database

```
sudo -u postgres psql
```
Then, inside psql (use a **new strong password**, letters and numbers only):
```
CREATE DATABASE bekur_bus;
CREATE USER bekur WITH PASSWORD 'NEW-DB-PASSWORD';
ALTER DATABASE bekur_bus OWNER TO bekur;
\q
```

## 6. Get the code

Switch to the app user and download the code from GitHub:
```
su - bekur
git clone https://github.com/BIRUKLOPISO/bekur-bus.git
cd bekur-bus
```
The repository is private: as **password**, GitHub needs a **personal access token**
(GitHub → Settings → Developer settings → Personal access tokens → Fine-grained →
access to `bekur-bus`, permission *Contents: Read-only*).

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt gunicorn
```

## 7. The server's .env file

Make two random secrets (run twice, copy each result):
```
python -c "import secrets; print(secrets.token_urlsafe(40))"
```
Create the file:
```
nano .env
```
Paste and fill in:
```
SECRET_KEY=FIRST-RANDOM-SECRET
DEBUG=False
ALLOWED_HOSTS=YOUR-DOMAIN
CSRF_TRUSTED_ORIGINS=https://YOUR-DOMAIN
DB_NAME=bekur_bus
DB_USER=bekur
DB_PASSWORD=NEW-DB-PASSWORD
SYNC_TOKEN=SECOND-RANDOM-SECRET
ADMIN_URL=dev-PICK-A-HARD-WORD/
```
Save: **Ctrl+O**, Enter, **Ctrl+X**. Then `chmod 600 .env`.

## 8. Prepare the app

```
python manage.py migrate
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py load_initial_data
python manage.py createsuperuser
```
`load_initial_data` prints the **real passwords** for Ato Dawit, Selam, Hana
and Meron. Write them down and give each person their own. They can change it
later with **የይለፍ ቃል ቀይር**.

## 9. Start the app, web server and HTTPS

```
exit
cp /home/bekur/bekur-bus/deploy/bekur.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now bekur
cp /home/bekur/bekur-bus/deploy/nginx-bekur.conf /etc/nginx/sites-available/bekur
nano /etc/nginx/sites-available/bekur
```
Change `YOUR-DOMAIN` to your domain, save, then:
```
ln -s /etc/nginx/sites-available/bekur /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
certbot --nginx -d YOUR-DOMAIN
```
Certbot asks for your email and renews the certificate automatically.
Now open **https://YOUR-DOMAIN** and log in.

## 10. Nightly database backups

```
su - bekur
echo "localhost:5432:bekur_bus:bekur:NEW-DB-PASSWORD" > ~/.pgpass
chmod 600 ~/.pgpass
chmod +x ~/bekur-bus/deploy/backup.sh
~/bekur-bus/deploy/backup.sh && ls ~/backups
crontab -e
```
Choose `nano` if asked, add this line at the end, save and exit:
```
30 2 * * * /home/bekur/bekur-bus/deploy/backup.sh
```
Every night at 02:30 a backup is saved; the last 14 days are kept.

## 11. Test a restore once (important)

```
createdb -h localhost -U bekur bekur_restore_test
pg_restore -h localhost -U bekur -d bekur_restore_test ~/backups/$(ls ~/backups | tail -1)
psql -h localhost -U bekur -d bekur_restore_test -c "SELECT count(*) FROM tickets_ticket;"
dropdb -h localhost -U bekur bekur_restore_test
```
If the count prints a number, your backups work. Repeat once a month.
(`createdb` needs permission: if it is refused, run as root:
`sudo -u postgres psql -c "ALTER USER bekur CREATEDB;"`)

## 12. Branch PCs: automatic passenger-list copy (each branch PC)

1. Make a folder `C:\Bekur` and copy `deploy\branch-backup.ps1` into it.
2. Open it with Notepad, set `YOUR-DOMAIN` and paste the **SYNC_TOKEN** from step 7. Save.
3. Open **Command Prompt** and run (one line):
   ```
   schtasks /Create /TN "Bekur passenger lists" /TR "powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File C:\Bekur\branch-backup.ps1" /SC MINUTE /MO 10
   ```
4. Wait 10 minutes. A folder **Bekur-Passenger-Lists** appears on the Desktop with
   PDFs for today and the next 2 days, and `_last-update.txt` shows the time.

**If the website is down:** open that folder, print the list for the bus, sell on
paper with the paper receipt book, and enter the tickets when the site is back.

## 13. Updating the app later

After you push changes to GitHub from your computer:
```
su - bekur
cd bekur-bus
git pull
source .venv/bin/activate
pip install -r requirements.txt gunicorn
python manage.py migrate
python manage.py collectstatic --noinput
exit
systemctl restart bekur
```

## Useful commands

| What | Command (as root) |
|---|---|
| Is the app running? | `systemctl status bekur` |
| App error messages | `journalctl -u bekur -n 50` |
| Reset a password | `su - bekur`, `cd bekur-bus`, `source .venv/bin/activate`, `python manage.py changepassword selam` |
| Security check | same folder: `python manage.py check --deploy` |
