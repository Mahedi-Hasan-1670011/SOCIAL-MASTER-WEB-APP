# GitHub Push Tracker

Repository: https://github.com/Mahedi-Hasan-1670011/SOCIAL-MASTER-WEB-APP

Every member pushes their own module from their **own GitHub account**, using the real commit date. Tick the box after you push. Update this file in your own pull request.

## 0. Rules

- Never commit `backend/.env` or `backend/serviceAccountKey.json`. They are already in `.gitignore`.
- One branch per member. Open a Pull Request into `main` when done.
- Your commit email must match a verified email in your GitHub account (**GitHub, Settings, Emails**), so the commit is linked to your profile.
- Do not edit another member's files. Ask the owner or send a PR.

## 1. Members and branches

| # | Member | GitHub email | Branch |
|---|--------|--------------|--------|
| 1 | Halima Afroz Barna | halimaafroz664@gmail.com | `feature/dashboard` |
| 2 | Fatem Seikh | fatema.fatemasheikh@gmail.com | `feature/create-post` |
| 3 | Mahinur Rahman | mahinurrahman831@gmail.com | `feature/scheduler` |
| 4 | MD. Mahedi Hasan | mahedi1670011@gmail.com | `main` (first push), `feature/settings-auth` |

## 2. Push order

1. **Mahedi pushes first** to create `main` with the base project (Section 3.4).
2. Mahedi adds Halima, Fatem and Mahinur as collaborators (**Repo, Settings, Collaborators, Add people**).
3. Each of the three accepts the invite, clones the repo and pushes their module (Sections 3.1 to 3.3).
4. Mahedi merges the Pull Requests.

## 3. What each member pushes

### 3.1 Halima Afroz Barna (Dashboard, Profile, Analytics)

| Done | File | Jira |
|------|------|------|
| [ ] | `src/pages/Dashboard.jsx` | SCRUM-11 |
| [ ] | `backend/api/analytics.py` | SCRUM-12 |
| [ ] | `src/pages/ProfileView.jsx` | SCRUM-13 |

Commit message: `Add Dashboard, Profile page and analytics API`

### 3.2 Fatem Seikh (Create Post, Publishing)

| Done | File | Jira |
|------|------|------|
| [ ] | `src/pages/PostCreator.jsx` | SCRUM-14 |
| [ ] | `backend/api/social_post.py` | SCRUM-15 |
| [ ] | `backend/services/facebook.py` | SCRUM-15 |
| [ ] | `backend/services/linkedin.py` | SCRUM-15 |
| [ ] | `backend/services/unified_post_service.py` | SCRUM-15 |
| [ ] | `backend/services/social_poster.py` | SCRUM-15 |
| [ ] | `backend/api/posts.py` | SCRUM-16 |

Commit message: `Add Create Post page and Facebook/LinkedIn publishing services`

Note: `instagram.py` and `twitter.py` are out of scope. They stay in the base project unchanged.

### 3.3 Mahinur Rahman (Scheduler, Calendar, Logs)

| Done | File | Jira |
|------|------|------|
| [ ] | `backend/api/scheduler.py` | SCRUM-17 |
| [ ] | `src/pages/CalendarView.jsx` | SCRUM-18 |
| [ ] | `backend/api/logs.py` | SCRUM-19 |
| [ ] | `backend/services/post_tasks.py` | SCRUM-20 |
| [ ] | `backend/services/celery_worker.py` | SCRUM-20 |
| [ ] | `backend/scheduler/run.py` | SCRUM-20 |

Commit message: `Add Scheduler, Calendar view, logs and due-post worker`

### 3.4 MD. Mahedi Hasan (Settings, Auth, Core, Deploy)

| Done | File or folder | Jira |
|------|----------------|------|
| [ ] | `src/pages/AuthView.jsx`, `src/firebaseAuth.js`, `src/firebaseconfig.js` | SCRUM-21 |
| [ ] | `backend/core/token_utils.py`, `backend/api/login_routes.py` | SCRUM-21 |
| [ ] | `backend/api/facebook_auth.py`, `backend/api/linkedin_auth.py`, `backend/api/twitter_auth.py` | SCRUM-22 |
| [ ] | `backend/api/connection_routes.py` | SCRUM-22 |
| [ ] | `src/pages/LandingPage.jsx`, `src/pages/SettingsView.jsx`, `src/App.jsx`, `src/main.jsx`, `src/api.js`, `src/components/*` | SCRUM-23 |
| [ ] | `public/privacy-policy.html`, `public/data-deletion.html` | SCRUM-24 |
| [ ] | `firebase.json`, `.firebaserc` | SCRUM-25 |
| [ ] | `backend/main.py`, `backend/core/config.py`, `backend/database/*`, `backend/requirements.txt`, `backend/Procfile`, `backend/railway.toml` | base |
| [ ] | `package.json`, `vite.config.js`, `index.html`, `eslint.config.js`, `.gitignore`, `TEAM_PLAN.md`, `GIT_PUSH_TRACKER.md` | base |

Commit message: `Add auth, settings, core config, database, deploy config and docs`

## 4. Commands

### First push (Mahedi only)

```powershell
cd e:\sdp400\sdp400web
git init -b main
git config user.name "MD.Mahedi Hasan"
git config user.email "mahedi1670011@gmail.com"
git remote add origin https://github.com/Mahedi-Hasan-1670011/SOCIAL-MASTER-WEB-APP.git
git add .
git status
git commit -m "Add base project: auth, settings, core, database, deploy config and docs"
git push -u origin main
```

Run `git status` before the commit and check that `.env` and `serviceAccountKey.json` are **not** listed.

### Halima, Fatem, Mahinur

```powershell
git clone https://github.com/Mahedi-Hasan-1670011/SOCIAL-MASTER-WEB-APP.git
cd SOCIAL-MASTER-WEB-APP
git config user.name "Your Name"
git config user.email "your-github-email"
git checkout -b feature/your-branch
# copy or edit only your own files (Section 3)
git add <your files>
git commit -m "<your commit message from Section 3>"
git push -u origin feature/your-branch
```

Then open a Pull Request on GitHub into `main`.

## 5. Progress summary

| Member | Files done | Pushed | Pull Request | Merged |
|--------|-----------|--------|--------------|--------|
| Halima | 0 / 3 | No | - | - |
| Fatem | 0 / 7 | No | - | - |
| Mahinur | 0 / 6 | No | - | - |
| Mahedi | 0 / 9 groups | No | - | - |

## 6. How to check after pushing

```powershell
git log --format="%h | %an <%ae> | %ad | %s" --date=short
git branch -r
```

Each commit should show the member's own name and email, and the real push date.
