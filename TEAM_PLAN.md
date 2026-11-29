# SocialMaster: Team Work Distribution

SocialMaster is a social media scheduler. It publishes to Facebook, Instagram, Twitter (X) and LinkedIn.

**Stack:** React (Vite, Tailwind) and FastAPI, with Firestore. It is deployed on Firebase Hosting and Railway.

## 1. Team members

| # | Name | GitHub email | Jira email | Role |
|---|------|--------------|------------|------|
| 1 | Halima Afroz Barna | halimaafroz664@gmail.com | - | Dashboard, Profile, Analytics |
| 2 | Fatem Seikh | fatema.fatemasheikh@gmail.com | - | Create Post, Publishing |
| 3 | Mahinur Rahman | mahinurrahman831@gmail.com | - | Scheduler, Calendar, Background jobs |
| 4 | MD. Mahedi Hasan | mahedi1670011@gmail.com | mdmehedihasan4148@gmail.com | Settings, Accounts, Auth, Deploy (Meta app owner) |

## 2. Overview chart

```mermaid
flowchart LR
    subgraph M1["Member 1: Halima"]
        D[Dashboard]
        P[Profile]
        A[Analytics API]
    end
    subgraph M2["Member 2: Fatem"]
        C[Create Post]
        S[Platform services]
    end
    subgraph M3["Member 3: Mahinur"]
        K[Scheduler / Calendar]
        L[Logs and Background jobs]
    end
    subgraph M4["Member 4: Mahedi"]
        T[Settings and Accounts]
        U[Auth, Landing, OAuth]
        X[Core, DB, Deploy]
    end
    C --> K --> L
    T --> C
    U --> T
    A --> D
```

## 3. Per-member distribution

### Member 1: Halima Afroz Barna (Dashboard and Profile)

| Part | Files |
|------|-------|
| Frontend | `src/pages/Dashboard.jsx`, `src/pages/ProfileView.jsx` |
| Backend | `backend/api/analytics.py`, profile endpoints (`GET/PUT /user/profile`, to be moved into new `backend/api/profile.py`) |

| Task | Status |
|------|--------|
| Dashboard stats (total, scheduled, published, failed, growth %) | Done |
| Facebook Page engagement analytics | Done |
| Profile view and edit (name, phone) | Done |
| Instagram analytics | Pending |
| Twitter analytics | Pending |
| LinkedIn analytics | Pending |
| Analytics export to CSV/Excel | Pending (mock only) |
| Profile photo upload | Pending |
| Remove dead files (`aa.jsx`, `a.jsx`, `LoginForm.jsx`, `SignupForm.jsx`, `PostForm.jsx`) | Pending |
| Write real README | Pending |
| Tests for analytics and profile | Pending |

### Member 2: Fatem Seikh (Create Post and Publishing)

| Part | Files |
|------|-------|
| Frontend | `src/pages/PostCreator.jsx` |
| Backend | `backend/api/posts.py`, `backend/api/social_post.py`, `backend/services/unified_post_service.py`, `backend/services/social_poster.py`, `backend/services/facebook.py`, `instagram.py`, `twitter.py`, `linkedin.py` |

| Task | Status |
|------|--------|
| Compose post, choose platforms, character limits | Done |
| Text and single-image post (4 platforms) | Done |
| Post list and delete (`/my-posts`, `/{id}`) | Done |
| Remove mock-success fallbacks (return real errors) | Pending |
| AI caption, hashtag and sentiment | Pending (mock alert only) |
| Video and multi-image posts | Pending |
| Drafts and post templates | Pending |
| LinkedIn: move to `/rest/posts` API, Company Page support | Pending |
| Larger image upload timeout | Pending |
| Tests for publishing | Pending |

### Member 3: Mahinur Rahman (Scheduler, Calendar, Logs)

| Part | Files |
|------|-------|
| Frontend | `src/pages/CalendarView.jsx` |
| Backend | `backend/api/scheduler.py`, `backend/api/logs.py`, `backend/services/post_tasks.py`, `backend/services/celery_worker.py`, `backend/scheduler/run.py` |

| Task | Status |
|------|--------|
| Schedule, update and delete post | Done |
| Calendar view and status chart | Done |
| Per-post logs | Done |
| Due-post claim and publish worker | Done |
| Fix calendar delete route (`/api/scheduler/{id}` vs `/delete/{id}`) | Pending |
| Failed post retry and notification | Pending |
| Store time in UTC (not naive local time) | Pending |
| Decide Celery or APScheduler, fix `requirements.txt` | Pending |
| Edit scheduled post UI | Pending |
| Tests for scheduler | Pending |

### Member 4: MD. Mahedi Hasan (Settings, Accounts, Auth, Deploy)

| Part | Files |
|------|-------|
| Frontend | `src/pages/SettingsView.jsx`, `AuthView.jsx`, `LandingPage.jsx`, `src/App.jsx`, `main.jsx`, `api.js`, `firebaseAuth.js`, `firebaseconfig.js`, `src/components/*` |
| Backend | `backend/main.py`, `core/config.py`, `core/token_utils.py`, `database/firestore.py`, `database/schemas.py`, `api/login_routes.py`, `api/connection_routes.py` (connection part), `api/facebook_auth.py`, `api/linkedin_auth.py`, `api/twitter_auth.py` |
| Meta app | Meta developer dashboard (mode, redirect URI, roles, privacy URLs) |

| Task | Status |
|------|--------|
| Firebase login and signup, JWT | Done |
| Facebook, LinkedIn and Twitter OAuth | Done |
| Instagram connect (auto and manual) and disconnect | Done |
| Privacy Policy and Data Deletion pages (`public/*.html`) | Done |
| Firebase Hosting deploy (`social-master-d1c63.web.app`) | Done |
| Move `localhost` URLs into env (`FRONTEND_URL`, `API_BASE`) | Pending (do first, others depend on it) |
| Token expiry tracking and refresh | Pending |
| OAuth `state` CSRF check | Pending |
| Password reset and email verification | Pending |
| Remove `.env` and `serviceAccountKey.json` from git, rotate keys | Pending |
| Deploy backend to Railway with env variables | Pending |
| Meta app: add team as Testers, final Live setup | Pending |

## 4. Page ownership

| Page | Frontend owner | Backend owner |
|------|----------------|---------------|
| Landing | Mahedi | Mahedi |
| Auth (login/signup) | Mahedi | Mahedi |
| Dashboard | Halima | Halima |
| Create Post | Fatem | Fatem |
| Scheduler / Calendar | Mahinur | Mahinur |
| Profile | Halima | Halima |
| Settings and Accounts | Mahedi | Mahedi |

## 5. Facebook app split

| Part | Owner |
|------|-------|
| Facebook connect, Page select, OAuth, Meta dashboard | Mahedi |
| Facebook post publishing (`services/facebook.py`) | Fatem |
| Facebook analytics (`analytics.py`) | Halima |

## 6. Coverage check (nothing left out)

| Module | Owner |
|--------|-------|
| Landing, Auth | Mahedi |
| Dashboard, Profile, Analytics API | Halima |
| Create Post, Posts API, Publish API | Fatem |
| 4 platform services, unified poster | Fatem |
| Scheduler API, Logs API | Mahinur |
| Background jobs (`post_tasks`, `celery_worker`, `scheduler/run`) | Mahinur |
| OAuth routes, Connections, Core, DB | Mahedi |
| Shared UI components, `App.jsx`, `api.js` | Mahedi |
| Deploy (Firebase, Railway), `.env` security | Mahedi |

## 7. Working rules

- Work in your own branch: `feature/dashboard`, `feature/create-post`, `feature/scheduler`, `feature/settings-auth`. Do not push directly to `main`.
- Shared files (`App.jsx`, `api.js`, `main.py`, `config.py`) are changed only by Member 4. Others send a request or a pull request.
- Member 4 first moves hardcoded URLs into env variables. Everyone else then uses those variables.
- Each member writes tests for their own module.
- Add Jira tasks for each row marked Pending.
