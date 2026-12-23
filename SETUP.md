# Setup with Podman

This guide is for friends who want to run the Department Website on their own computer with Podman.
You do not need Python or Node. Podman builds and runs everything.

## What you need

- Podman 5 or newer, with `podman compose` working. (Check with `podman compose version`.)
- Git, or the project as a zip file.
- A web browser.
- Only for the Firebase mode: the Firebase values from the project owner, or your own Firebase project.

## 1. Get the code

```bash
git clone <repo-url> department-website
cd department-website
```

The repo does not contain secrets. These files are git-ignored and must be created on your machine:

- `backend/.env`
- `frontend/.env`
- `backend/firebase-service-account.json`
- `department.db` and `backend/var/attachments/` (made by the app)

Then pick one of the two modes below.

## Mode A: Dev login (no Firebase) — fastest

Use this mode to look at the app. Sign-in needs only a test email and no password.

1. Make the backend env file:

   ```bash
   cp backend/.env.example backend/.env
   ```

   `DEV_AUTH=true` is already set in the example. Leave it as it is.

2. Make an empty placeholder for the service account file. Compose mounts this path.

   ```bash
   touch backend/firebase-service-account.json
   ```

3. Make the frontend env file. Empty values are fine in this mode.

   ```bash
   cp frontend/.env.example frontend/.env
   ```

4. Build and start both containers:

   ```bash
   podman compose --env-file frontend/.env up -d --build
   ```

5. Open <http://localhost:3000>.

### Test accounts (dev login only)

Sign in with one of these emails. No password is needed.

| Email | Result |
|---|---|
| `hodcseds@rgmcet.edu.in` | HOD |
| `22b81a0501@rgmcet.edu.in` | Student |
| `ravi.kumar@rgmcet.edu.in` | Faculty, waits for HOD approval |
| `someone@gmail.com` | Denied, not a college address |

Try this flow: sign in as `ravi.kumar@rgmcet.edu.in` and see that posting is blocked. Sign out and sign in as the HOD. Open **Faculty approval** and approve the faculty account. Sign in as faculty again and post.

## Mode B: Firebase sign-in

Use this mode to test the real sign-in. It needs a Firebase project.

### Get the values

Ask the project owner for the values, or make your own Firebase project.

For your own project:

1. Open the [Firebase console](https://console.firebase.google.com/) and create a project.
2. Go to **Authentication → Sign-in method** and turn on **Email/Password**.
   Turn on **Google** only if your college uses Google Workspace accounts; then set `VITE_FIREBASE_GOOGLE_SIGN_IN=true` too.
3. Go to **Project settings → Your apps → Web app** and register an app. Copy the config values.
4. Go to **Project settings → Service accounts → Generate new private key** and save the JSON file.

### Fill the files

1. `backend/.env` — copy from the example and set:

   ```
   DEV_AUTH=false
   FIREBASE_PROJECT_ID=<your project id>
   FIREBASE_CREDENTIALS_FILE=/run/secrets/firebase-service-account.json
   ```

   Compose sets the file path for you, so keep the value above.

2. Put the service account JSON file at `backend/firebase-service-account.json`.
   This file is a private key. Never commit it or post it in group chat. Share it only with trusted people, or let each friend make their own key.

3. `frontend/.env` — fill the required values from the web app config:

   ```
   VITE_FIREBASE_API_KEY=...
   VITE_FIREBASE_AUTH_DOMAIN=...
   VITE_FIREBASE_PROJECT_ID=...
   VITE_FIREBASE_APP_ID=...
   VITE_FIREBASE_STORAGE_BUCKET=...
   VITE_FIREBASE_MESSAGING_SENDER_ID=...
   VITE_FIREBASE_GOOGLE_SIGN_IN=false
   ```

   These web values are public. They are built into the page, so rebuild after you change them.

4. Start the containers:

   ```bash
   podman compose --env-file frontend/.env up -d --build
   ```

5. Open <http://localhost:3000> and click **Create an account**. Use a college email address, set a password, then open the verification link from the email. The app refuses the account until you verify the email.

### Authorized domains

`localhost` is allowed by default, so <http://localhost:3000> works. If you serve the site from another host name or address, add it in **Authentication → Settings → Authorized domains**.

## Everyday commands

Run these from the project folder.

| Task | Command |
|---|---|
| Start or rebuild | `podman compose --env-file frontend/.env up -d --build` |
| Stop | `podman compose --env-file frontend/.env down` |
| Backend logs | `podman compose --env-file frontend/.env logs -f backend` |
| Frontend logs | `podman compose --env-file frontend/.env logs -f frontend` |
| Check the API | `curl http://localhost:3000/api/health` |
| Run the expiry job once | `podman exec gen-ai-backend python -m app.jobs.expiry` |

`/api/health` shows `"dev_auth": true` for Mode A and `"dev_auth": false` for Mode B.

Rebuild after you change `frontend/.env`: the Firebase values are built into the page at build time.

## Problems

- **The sign-in page shows a setup message.** The server has `DEV_AUTH=false` but the page was built without Firebase keys. Fill `frontend/.env` and rebuild, or set `DEV_AUTH=true` for Mode A.
- **"Verify your email address first."** Open the verification link that Firebase sent to the email address.
- **Sign-in fails with an authorized domain error.** Add the host name to Firebase Authorized domains.
- **Port 3000 is already in use.** Change `"3000:80"` to another port, for example `"3001:80"`, in `compose.yaml`. Then open <http://localhost:3001>.
- **The backend container does not start.** Check that `backend/.env` exists and that `backend/firebase-service-account.json` exists. An empty file is fine in Mode A.
- **A change in `frontend/.env` has no effect.** Run the start command again with `--build`.
