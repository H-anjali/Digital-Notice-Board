# Setup with Podman

This guide is for friends who want to use the Department Website with Podman.
You do not need Python or Node. Podman builds and runs everything.

You have two ways to use the site:

- **Option 1 (recommended):** one person runs the site, and the others open it in a browser. All of you work on the same data.
- **Option 2:** each person runs a separate copy on their own computer, with an empty database.

## What you need

- Podman 5 or newer, with `podman compose` working. (Check with `podman compose version`.)
- Git, or the project as a zip file.
- A web browser.
- Only for Option 2 (your own copy): the Firebase values from the project owner, or your own Firebase project.

## Pick one option

There are two ways to work on the project. Pick one.

| Option | What it means | Who needs the code |
|---|---|---|
| **Option 1: shared website** | One person runs the site. Everyone else opens that address in the browser. All of you see the same posts and the same data. | Only the host |
| **Option 2: your own copy** | Each person runs the app on their own computer. Each copy has its own empty database. | Everyone |

Use Option 1 when the team works together. Use Option 2 only to test a change on your own machine.

## Option 1: Use the shared website (recommended)

One person is the **host**. The host runs the app. The others are **users**. They need no code, no Podman, no keys, and no `.env` file. They only need a browser.

Do this on the host computer one time.

1. Follow Option 2A or 2B below on the host. Option 2A is the fastest to start. Option 2B is the real college sign-in.

2. Find the host address on the network. Run this:

   ```bash
   hostname -I
   ```

   Use the address that starts with `192.168.` or `10.`. Example: `192.168.1.20`.

3. Keep port 3000 open in the host firewall. On Fedora or RHEL, run:

   ```bash
   sudo firewall-cmd --add-port=3000/tcp --permanent
   sudo firewall-cmd --reload
   ```

   On Ubuntu, run `sudo ufw allow 3000/tcp` instead. If the firewall is off, skip this step.

4. Leave the host computer on and connected while the team works.

Give the users this address:

```
http://192.168.1.20:3000
```

Replace the address with your own. They open it in the browser and sign in. They see the same posts and files, because the database and the files stay on the host.

### Limits of the shared site

- **Same network only.** The users must be on the same Wi-Fi or LAN as the host. For access over the internet, the host needs a hosted server, a VPN, or a tunnel.
- **The host must stay on.** If the host stops the containers or shuts down, the site is down for everyone.
- **One database.** Everyone writes to the same `backend/department.db` on the host. Take a backup copy of that file before big changes.
- **Dev login has no password.** In Option 2A, anyone who knows an email can sign in as that person, including the HOD. Use Option 2B for real use. In either option, each user should sign in with their own college email, not the HOD email.
- **Firebase sign-in:** add the host address (for example `192.168.1.20`) in **Authentication → Settings → Authorized domains** if the users use Google sign-in.
- **A code change needs a restart on the host.** The users see the change after the host runs the start command again with `--build`.

## Option 2: Run your own copy

The repo does not contain secrets. These files are git-ignored and must be created on your machine:

- `backend/.env`
- `frontend/.env`
- `backend/firebase-service-account.json`
- `department.db` and `backend/var/attachments/` (made by the app)

Get the code first:

```bash
git clone <repo-url> department-website
cd department-website
```

Then pick 2A or 2B. A copy made this way has its own empty database. It does not show the posts from the host.

## Option 2A: Dev login (no Firebase) — fastest

Use this option to look at the app. Sign-in needs only a test email and no password.

1. Make the backend env file:

   ```bash
   cp backend/.env.example backend/.env
   ```

   `DEV_AUTH=true` is already set in the example. Leave it as it is.

2. Make an empty placeholder for the service account file. Compose mounts this path.

   ```bash
   touch backend/firebase-service-account.json
   ```

3. Make the frontend env file. Empty values are fine in this option.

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

## Option 2B: Firebase sign-in

Use this option to test the real sign-in. It needs a Firebase project.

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

`localhost` is allowed by default, so <http://localhost:3000> works. If you serve the site from another host name or address, add it in **Authentication → Settings → Authorized domains**. For Option 1, add the host address too, for example `192.168.1.20`.

## Everyday commands

Run these from the project folder, on the machine that runs the app (the host, in Option 1).

| Task | Command |
|---|---|
| Start or rebuild | `podman compose --env-file frontend/.env up -d --build` |
| Stop | `podman compose --env-file frontend/.env down` |
| Backend logs | `podman compose --env-file frontend/.env logs -f backend` |
| Frontend logs | `podman compose --env-file frontend/.env logs -f frontend` |
| Check the API | `curl http://localhost:3000/api/health` |
| Run the expiry job once | `podman exec gen-ai-backend python -m app.jobs.expiry` |

`/api/health` shows `"dev_auth": true` for Option 2A and `"dev_auth": false` for Option 2B.

Rebuild after you change `frontend/.env`: the Firebase values are built into the page at build time.

## Problems

- **The sign-in page shows a setup message.** The server has `DEV_AUTH=false` but the page was built without Firebase keys. Fill `frontend/.env` and rebuild, or set `DEV_AUTH=true` for Option 2A.
- **"Verify your email address first."** Open the verification link that Firebase sent to the email address.
- **Sign-in fails with an authorized domain error.** Add the host name to Firebase Authorized domains.
- **Port 3000 is already in use.** Change `"3000:80"` to another port, for example `"3001:80"`, in `compose.yaml`. Then open <http://localhost:3001>.
- **The backend container does not start.** Check that `backend/.env` exists and that `backend/firebase-service-account.json` exists. An empty file is fine in Option 2A.
- **A change in `frontend/.env` has no effect.** Run the start command again with `--build`.
- **A friend cannot open the shared address.** Check these four things: your host is on and the containers run (`podman ps`); both computers are on the same Wi-Fi or LAN; port 3000 is open in your firewall; and your friend uses your address, not `localhost`. `localhost` always means their own computer.
- **A friend sees an empty feed on the shared site.** They are probably signed in to their own copy, or to a different Firebase project, not to your site. Check the address in their browser: it must be your host address, for example `http://192.168.1.20:3000`.
- **A friend cannot sign in on the shared site.** In Option 2B, their college email must be verified, and the host address must be in **Authorized domains**. In Option 2A, any email works; ask them to use their own college email.
