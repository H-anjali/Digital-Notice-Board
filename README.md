# Department Website

A responsive website that replaces the department WhatsApp group for official communication.
Built from `department-website-prd.md` and `department-website-trd.md`.

**Status:** first working version. Backend and front end run locally. Sign-in uses Firebase
Authentication (email and password) when `DEV_AUTH=false`; a dev login keeps the app runnable
without Firebase keys.

## What is built

| PRD/TRD item | Where |
|---|---|
| Sign-in and role assignment (`student`, `faculty`, `hod`) | `backend/app/auth.py` |
| Faculty starts `pending`, HOD approves, approver and time recorded | `backend/app/routers/admin.py` |
| Posts in Attendance, Exam Information, Opportunities, Announcements | `backend/app/routers/posts.py` |
| Ownership rules: own post, or HOD for any post | `_can_change` in `posts.py` |
| Attachments: PDF, DOCX, JPG/JPEG, PNG, 10 MB limit, private storage | `backend/app/files.py`, `storage.py` |
| In-website notifications and history | `backend/app/routers/notifications.py` |
| Six-month file expiry, post rule differs by area | `backend/app/jobs/expiry.py` |
| Retry without duplicate posts | `Idempotency-Key` header on `POST /api/posts` |
| Website: sign-in, feed, new post, notifications, faculty approval | `frontend/src` |
| Firebase web SDK: sign up, sign in, password reset, optional Google | `frontend/src/firebase.js`, `AuthContext.jsx` |

## Run it

For a Podman-based setup you can give to friends, see [`SETUP.md`](SETUP.md).

Two terminals.

**Backend**

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

The API is on `http://127.0.0.1:8010`. Interactive docs: `http://127.0.0.1:8010/docs`.

**Expiry job** (separate terminal or a cron job)

```bash
cd backend
.venv/bin/python -m app.jobs.expiry            # run once
.venv/bin/python -m app.jobs.expiry --loop --interval 3600
```

**Front end**

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Try it locally

With `DEV_AUTH=true`, sign in with a college email and no password:

| Email | Role on first sign-in |
|---|---|
| `hodcseds@rgmcet.edu.in` | HOD |
| `22b81a0501@rgmcet.edu.in` | Student (local part starts with a digit) |
| `ravi.kumar@rgmcet.edu.in` | Faculty, waiting for approval |
| `someone@gmail.com` | Denied, not a college address |

Steps: sign in as `ravi.kumar…`, see that posting is blocked, then sign in as the HOD, open
**Faculty approval**, approve the account, and sign in as faculty again to post.

## Checks

```bash
cd backend
.venv/bin/python scripts/smoke.py http://127.0.0.1:8010
```

This runs the PRD QA checklist against a live server: roles, permissions, ownership, approvals,
attachments (size and type), notifications, soft delete, and the six-month expiry rules.
Last run: 26 of 26 checks passed.

For the sign-in page, I checked both modes with headless Chrome: the dev form when
`DEV_AUTH=true`, and the email/password form with password reset and Google when the server has
`DEV_AUTH=false` and the Firebase keys are set. The sign-up screen is built, but I did not click
through it in a browser: that needs a real email inbox for the verification link.

## Firebase sign-in

The website uses the Firebase web SDK. Two places hold the Firebase values.

**Website** (public keys): copy `frontend/.env.example` to `frontend/.env` and fill the four
required values from the Firebase console: Project settings → Your apps → Web app.

```bash
cd frontend
cp .env.example .env
# edit .env
npm run dev
```

**Server**: set `DEV_AUTH=false`, `FIREBASE_PROJECT_ID`, and `FIREBASE_CREDENTIALS_FILE` (the
service account JSON file) in `backend/.env`. Install the Admin SDK:
`.venv/bin/pip install firebase-admin`.

In the Firebase console:

1. Authentication → Sign-in method: turn on **Email/Password**. Set **Google** on only if the
   college uses Google Workspace accounts; then also set `VITE_FIREBASE_GOOGLE_SIGN_IN=true`.
2. Authentication → Settings → Authorized domains: add every address the website uses
   (`localhost` is there by default).
3. Users create their own accounts with **Create an account** on the sign-in page, or the HOD
   creates them in the console. The role comes from the email address rules in
   `backend/app/auth.py`; the website cannot set a role.

### Sign-up

Open the sign-in page and click **Create an account**. The form asks for a college email, an
optional name, and a password two times.

- The page refuses any address that does not end with `@` plus `COLLEGE_DOMAIN`. The server
  checks the domain and the role rules again, so a wrong address cannot get in.
- Firebase sends a verification link to the address. The account works only after the user opens
  that link: the server refuses unverified addresses with "Verify your email address first."
- Student accounts work at once. New faculty accounts wait for HOD approval before they can post.
  The HOD account needs no approval.
- A denied address is signed out of the website. Anyone can still make an unused Firebase account
  with a non-college address, because the web SDK cannot block account creation. The server
  refuses it, and College IT can delete such accounts in the Firebase console.
- To turn sign-up off, set **Authentication → Settings → User actions → Enable create (sign-up)**
  to off in the Firebase console. The sign-in page then shows the Firebase error message.

If the website has no Firebase keys while the server has real sign-in on, the sign-in page shows
a setup message instead of a form.

## Production setup (before the pilot)

1. **Sign-in.** Finish the Firebase steps above. Set `DEV_AUTH=false` on the server.
2. **Database.** Set `DATABASE_URL` to PostgreSQL. Tables are created on startup; add Alembic
   migrations before real data exists.
3. **Storage.** The provider is still an open decision. `backend/app/storage.py` is the only file
   to change; implement `save`, `read`, and `delete` for the chosen provider.
4. **Server.** Use a production server, HTTPS, and a secret `DEV_AUTH_SECRET` (or leave dev auth off).
5. **CORS.** Set `CORS_ORIGINS` to the real website address.

## Open decisions (from the documents)

- Server, database, and file storage provider and location. College IT decides.
- Data retention, backup rotation (expired files must leave backups too), and audit rules.
- Who reviews an account whose address matches no pattern.
- Accessibility checks and the supported browser versions.
- Pilot exit criteria and who signs off.

## Notes on choices

- **SQLite for local work**, PostgreSQL in production. Same code, different `DATABASE_URL`.
- **Storage behind one interface**, so the provider choice can arrive late (TRD section 10).
- **Soft delete** keeps the row with `deleted_by_id` and `deleted_at`, per the December 21 decision.
- **Notifications are rows per student.** With about 200 users this is simple and keeps history.
- **The expiry job runs as a separate command**, not inside the web process, so it can be a cron
  job or a scheduled task on the chosen host.
