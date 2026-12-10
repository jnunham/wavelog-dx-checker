# DX Needed: Wavelog DX Checker

Find out which DX stations in the weekly **ARRL DX Bulletin** are DXCC entities you
still need, checked against your own [Wavelog](https://www.wavelog.org) log.

- **Paste or drop** a bulletin into the web page and see what's needed: new ones,
  ones you've worked but still need a QSL for, and optional band/mode slots.
- **Or let it watch your Gmail:** when a new bulletin arrives it checks it and
  emails you, e.g. *"DX Needed: 2 new ones, 1 to QSL in ARLD045"*. Nothing is sent
  when there's nothing new.

It uses only the Python standard library, in a small Alpine container (about 50 MB,
about 20 MB RAM). Your Wavelog stays private: nothing needs to be exposed to the internet.

## Install

    git clone https://github.com/jnunham/wavelog-dx-checker.git
    cd wavelog-dx-checker
    docker compose up -d --build
    docker logs wavelog-dx-checker        # shows your one-time setup code

Open **http://<your-server>:8080** and follow the setup screen:

1. **Setup code**: the code from `docker logs`. This stops anyone else on your network
   from claiming the app before you do.
2. **Wavelog**: your Wavelog address and an API key (Wavelog → account menu →
   API Keys; read-only is enough). Press *Test connection*.
3. **Email alerts** (optional): your Gmail address and a Gmail **app password**.
   - Turn on 2-Step Verification on your Google account.
   - Create an app password at https://myaccount.google.com/apppasswords
   - Check IMAP is enabled (Gmail → Settings → Forwarding and POP/IMAP).
   - Make sure the ARRL DX Bulletin is emailed to you (ARRL member email settings).
4. **Admin password**: what you'll sign in with from now on.

Everything can be changed later under **Settings**.

## How the email alerts work

- Every few hours it looks through **All Mail** (so mail a Gmail filter has archived is
  found too) from the last two weeks, for mail whose subject contains **ARLD**,
  **DX Bulletin** or **DX News**. You can change the words in Settings.
- Read or unread doesn't matter. It opens mail without marking it, and never moves
  or deletes anything.
- **Only the latest bulletin:** if it finds several it hasn't handled (on the first
  run, or after the container was off), it alerts on the newest one only and skips
  the rest. A bulletin more than 10 days old never alerts (`MAIL_MAX_AGE_DAYS`).
- **Only stations still to come or on the air:** activity dates are read from each
  write-up ("from November 14 to 28", "until February"). Stations whose dates have
  passed are left out of the alert, and shown under "already finished" on the page.
  Write-ups without dates are kept, because it can't tell when those end.
- **No duplicates:** each bulletin is handled once. Its unique message ID is
  remembered in `/data/state.json`, so later checks skip it.
- The page shows what the last check searched and found. **Check inbox now** runs a
  check immediately; **Re-check latest** runs the newest bulletin again and emails
  the result, which is handy for testing.
- If nothing matches, the status line lists recent mail from ARRL so you can see
  which subject to add.

## DX Hunter link

[DX Hunter](https://github.com/jnunham/dxhunter) can use the stations from your latest
bulletin to tag their spots as **DXpeditions**, so they stand out and aren't hidden when
they operate off the usual frequencies (Fox/Hound on 14.090, say).

1. Here, open **Settings › DX Hunter link** and copy the address and key.
2. In DX Hunter, open **Station settings › DXpedition list** and paste them.

DX Hunter then reads `GET /api/dxpeditions` (with `Authorization: Bearer <key>`) a few
times a day. It gets each station's call, DXCC entity, activity dates and whether it's a
new one, a QSL you still need, a slot, or one you have. Stations whose dates have passed
are left out. The key only allows reading that list; **New key** replaces it at once.

The list is saved each time a bulletin is checked. If you installed before this feature,
the next inbox check fills it in from your newest bulletin without sending an email.

## How your details are protected

- Settings are kept in `/data/config.json` on the container's own Docker volume,
  with file mode `0600`, owned by an unprivileged user (the container never runs as root).
- Your Wavelog key and Gmail app password are never sent back to the browser.
  The settings page only shows that they're set.
- The admin password is stored only as a salted PBKDF2-SHA256 hash (600k rounds).
- Sign-in uses an `HttpOnly`, `SameSite=Strict` cookie. Repeated wrong passwords
  lock that address out for a while. Changing the password signs out other browsers.
- The Gmail connection only reads: the folder is opened read-only, and nothing is
  marked, moved or deleted. The app password can't change your Google account
  settings, and you can revoke it any time.
- The container runs with a read-only filesystem, no Linux capabilities and a memory cap.
- Nothing is in this repository except code. Your settings never leave your server.

The Wavelog key and Gmail app password have to be stored in a form the app can read,
because it checks your mail while you're away. They're protected by file permissions
and the Docker volume rather than encryption: encrypting them with a key kept next to
them on the same disk wouldn't add real protection. Keep the server itself secure. If
you open the page from outside your home network, put it behind HTTPS (e.g. a reverse
proxy or Cloudflare Tunnel) and set `COOKIE_SECURE=1`.

### Forgot your admin password?

    docker exec -it wavelog-dx-checker python settings.py reset-password

### Start over completely

    docker compose down -v        # deletes the volume, including all settings

## What the results mean

| Label | Meaning |
|---|---|
| **NEW ONE** | You've never confirmed this DXCC entity |
| **NEED QSL** | Not confirmed, but you've worked a listed station (✓). Chase the card or LoTW |
| **BAND SLOT / MODE SLOT** | You have the entity, but not confirmed on the band (and mode) you picked |

QSL managers ("QSL via EA5GL"), operators' home calls ("F6ABC will be QRV as 5R8XX")
and credit lines ("provided by K1XYZ") are skipped so they don't show up as false needs.

## Updating

    git pull && docker compose up -d --build

Your settings live on the volume, so they survive updates.

## Advanced

Any setting can also be given as an environment variable in `docker-compose.yml`
(then it's fixed and greyed out on the settings page). This is handy with Docker secrets:

| Variable | Setting |
|---|---|
| `WAVELOG_URL`, `WAVELOG_KEY` | Wavelog address and API key (`wl2_...` = API v2, Wavelog 3.1+) |
| `WAVELOG_INSECURE`, `WAVELOG_NO_INDEX_PHP`, `WAVELOG_STATION_IDS` | Advanced Wavelog options |
| `MAIL_USER`, `MAIL_PASSWORD`, `MAIL_TO` | Gmail address, app password, alert recipient |
| `MAIL_CHECK_HOURS`, `MAIL_FOLDER`, `MAIL_SUBJECT`, `MAIL_FROM_FILTER` | When and where to look (defaults: 4, All Mail, `ARLD, DX Bulletin, DX News`) |
| `MAIL_BAND`, `MAIL_MODE`, `MAIL_NOTIFY_NONE`, `PUBLIC_URL` | Alert options |
| `MAIL_MAX_AGE_DAYS` | Never alert on a bulletin older than this (default 10) |
| `FEED_KEY` | Fix the DX Hunter link key instead of using a generated one |
| `MAIL_IMAP_HOST`, `MAIL_SMTP_HOST` | For providers other than Gmail (IMAP SSL 993, SMTP SSL 465) |
| `LOOKUP_DELAY`, `CACHE_MINUTES`, `MAX_CALLS`, `PORT`, `COOKIE_SECURE` | Server tuning |

Test the email alert without waiting or sending anything:

    docker exec wavelog-dx-checker python mailwatch.py --once --dry-run --resend

Command-line use, without the web app:

    WAVELOG_URL=... WAVELOG_KEY=... python3 dxcheck.py bulletin.txt --band 20m --csv needed.csv
