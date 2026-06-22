# Full Project Map — EduPrime LMS

## 1. Template Inheritance Tree

```
base.html (Main public layout: navbar, footer, dark mode, chat, messages)
│
├── home.html           (Landing page)
├── login.html          (Email/Google login)
├── courses.html        (Static course listing)
├── results.html        (Empty results skeleton)
├── topup.html          (Wallet top-up skeleton)
├── wallet_dashboard.html (Wallet + transaction history)
├── profile.html        (User profile settings)
├── finance_base.html   (Finance layout — extends base.html)
│   ├── finance_dashboard.html
│   └── finance_profile.html
│
├── teacher_base.html   (Teacher layout — independent, NOT from base.html)
│   ├── teacher/dashboard.html
│   ├── teacher/profile.html
│   ├── teacher/wallet.html
│   ├── teacher/create_test.html
│   ├── teacher/choose_method.html
│   ├── teacher/edit_test.html
│   ├── teacher/add_questions.html
│   └── developer/users.html
│
└── student/
    └── take_test.html   (Skeleton — extends base.html via block content)
```

**Key distinction:**
- `base.html` = public site (students, guests). Has global nav, footer, chat widget.
- `teacher_base.html` = teacher panel. Independent layout, no public nav, dark/glass sidebar.
- `finance_base.html` = finance panel. Extends `base.html` with finance-specific nav.

---

## 2. URL Routing Map

### App: `users` (prefix: `/`)

| URL Path | View Function | URL Name | Methods | Auth Required | Role Restriction |
|---|---|---|---|---|---|
| `/` | `home_view` | `home` | GET | No | None (all) |
| `/login/` | `login_view` | `login` | GET, POST | No | None (all) |
| `/profile/` | `profile_view` | `profile` | GET, POST | ✅ Yes | None (all) |
| `/profile/delete/` | `delete_account_view` | `delete_account` | POST | ✅ Yes | None (all) |
| `/logout/` | `logout_view` | `logout` | GET | No | None (all) |
| `/courses/` | `courses_view` | `courses` | GET | No | None (all) |
| `/results/` | `results_view` | `results` | GET | ✅ Yes | None (all) |
| `/top-up/` | `topup_view` | `topup` | GET | ✅ Yes | None (all) |
| `/wallet/` | `wallet_dashboard_view` | `wallet_dashboard` | GET | ✅ Yes | None (all) |
| `/change-password/` | `change_password_view` | `change_password` | GET, POST | ✅ Yes | None (all) |
| `/finance/` | `finance_dashboard_view` | `finance_dashboard` | GET, POST | ✅ Yes | `finance`, `superadmin` |
| `/finance/profile/` | `finance_profile_view` | `finance_profile` | GET, POST | ✅ Yes | `finance`, `superadmin` |
| `/google/login/` | `google_login` | `google_login` | GET | No | None (all) |
| `/google/callback/` | `google_callback` | `google_callback` | GET | No | None (all) |

### App: `lms` (prefix: `/lms/`)

| URL Path | View Function | URL Name | Methods | Auth Required | Role Restriction |
|---|---|---|---|---|---|
| `/lms/teacher/dashboard/` | `teacher_dashboard_view` | `teacher_dashboard` | GET | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/profile/` | `teacher_profile_view` | `teacher_profile` | GET, POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/wallet/` | `teacher_wallet_view` | `teacher_wallet` | GET | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/create/` | `teacher_create_test_view` | `create_test` | GET, POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/<id>/choose-method/` | `teacher_choose_method_view` | `choose_method` | GET | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/<id>/questions/` | `teacher_add_questions_view` | `add_questions` | GET, POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/<id>/edit/` | `teacher_edit_test_view` | `edit_test` | GET, POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/<id>/delete/` | `teacher_delete_test_view` | `delete_test` | POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/question/<id>/delete/` | `teacher_delete_question_view` | `delete_question` | POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/teacher/test/<id>/upload-word/` | `teacher_upload_word_view` | `upload_word` | POST | ✅ Yes | `teacher`, `admin`, `superadmin` |
| `/lms/developer/users/` | `developer_users_view` | `developer_users` | GET, POST | ✅ Yes | `superadmin` only |
| `/lms/test/<id>/take/` | `student_take_test_view` | `take_test` | GET | ✅ Yes | None (all logged-in) |

---

## 3. View-by-View Documentation

### 3.1 `users/views.py` (Public + Finance + Auth)

#### `home_view` (GET)
- **Logic:** Simple landing page render. Role-based redirect links for logged-in users.
- **Template:** `home.html`
- **Context:** None

#### `login_view` (GET, POST)
- **Logic:** GET → renders login form. POST → authenticates via email+password. On success, redirects `finance` users to `/finance/`, others to `/`.
- **Template:** `login.html`
- **Context:** None

#### `profile_view` (GET, POST)
- **Logic:** GET → shows profile form + password form. POST with `change_password` → updates password. POST with `update_profile` → updates name, avatar, username (one-time).
- **Template:** `profile.html`
- **Context:** `{'user': request.user, 'password_form': password_form}`

#### `delete_account_view` (POST)
- **Logic:** Deletes current user. Redirects to home.
- **Template:** None (redirect only)

#### `google_login` (GET)
- **Logic:** Constructs Google OAuth2 URL with client ID and redirect URI. Redirects user to Google consent screen.
- **Template:** None (redirect only)

#### `google_callback` (GET)
- **Logic:** Receives OAuth code → exchanges for access token → fetches user info from Google. Creates or logs in `CustomUser` via `google_id`. Sets unusable password for new Google users.
- **Template:** None (redirect to `home`)

#### `courses_view` (GET)
- **Logic:** Renders a static courses listing page.
- **Template:** `courses.html`
- **Context:** None

#### `results_view` (GET)
- **Logic:** Renders a static/skeleton results page.
- **Template:** `results.html`
- **Context:** None

#### `topup_view` (GET)
- **Logic:** Skeleton for wallet top-up.
- **Template:** `topup.html`
- **Context:** None

#### `wallet_dashboard_view` (GET)
- **Logic:** Displays the user's wallet balance and transaction history with income/expense totals.
- **Template:** `wallet_dashboard.html`
- **Context:** `{'wallet': wallet, 'transactions': transactions, 'total_income': ..., 'total_expense': ...}`

#### `change_password_view` (GET, POST)
- **Logic:** GET → redirects to home. POST → validates old password (if set), checks new passwords match, min 8 chars, saves new password. Keeps session alive.
- **Template:** None (redirect to profile referrer)

#### `finance_dashboard_view` (GET, POST)
- **Logic:** GET → shows transaction table. POST → deposits or withdraws funds from a user's wallet by `unique_id`. Validates amount > 0 and sufficient balance for withdrawals.
- **Template:** `finance_dashboard.html`
- **Context:** `{'transactions': transactions}`

#### `finance_profile_view` (GET, POST)
- **Logic:** Same pattern as `teacher_profile_view` but for finance role. Allows avatar upload/delete and name editing.
- **Template:** `finance_profile.html`
- **Context:** None

---

### 3.2 `lms/views.py` (Teacher + Student)

#### `teacher_dashboard_view` (GET)
- **Logic:** 
  1. Check `user_type` in `['teacher', 'admin', 'superadmin']`
  2. Fetch `Test.objects.filter(author=request.user)` ordered by `-created_at`
  3. Count total and active tests
- **Template:** `teacher/dashboard.html`
- **Context:** `{'my_tests': my_tests, 'total_tests': ..., 'active_tests': ...}`

#### `teacher_profile_view` (GET, POST)
- **Logic:** 
  1. Check role
  2. POST: handle avatar upload/delete, first_name, last_name updates
- **Template:** `teacher/profile.html`
- **Context:** `{'subject_choices': CustomUser.SUBJECT_CHOICES}`

#### `teacher_wallet_view` (GET)
- **Logic:** Check role, render wallet page.
- **Template:** `teacher/wallet.html`
- **Context:** None (uses `request.user.wallet` in template)

#### `teacher_create_test_view` (GET, POST)
- **Logic:**
  1. Check role
  2. POST: extract `title`, `description`, `price`, `cover_image`, `youtube_link`
  3. Create `Test` object with `author=request.user`
  4. Redirect to `choose_method` page
- **Template:** `teacher/create_test.html`
- **Context:** None

#### `teacher_choose_method_view` (GET)
- **Logic:**
  1. Check role, get `test` by ID
  2. If test already has questions → skip to `add_questions`
  3. Otherwise, show choose-method page (manual vs AI)
- **Template:** `teacher/choose_method.html`
- **Context:** `{'test': test}`

#### `teacher_add_questions_view` (GET, POST) — **Core View**
- **Logic:**
  - **GET:** `?q=N` → load question N in edit mode. `?new_order=N` → empty form for slot N (new question). No params → default to first existing question.
  - **POST:** Save question text + 4 answers + correct answer + image. Two submit buttons:
    - `save_and_next` → find next question in DB (`order__gt=current`), redirect to `?q=N`. If none, fallback to `?new_order=N+1` or dashboard.
    - `save_and_exit` → redirect to `teacher_dashboard`.
  - **Grid:** After save, recalculates `filled_orders` list for the 50-slot test map.
- **Template:** `teacher/add_questions.html`
- **Context:** `{'test': test, 'filled_orders': [...], 'next_order': N, 'editing_question': obj, 'edit_data': {...}}`

#### `teacher_edit_test_view` (GET, POST)
- **Logic:**
  1. Check role, get `test` by ID
  2. POST: update `title`, `description`, `price`, `youtube_link`, `status`, `cover_image`
  3. Redirect to `add_questions`
- **Template:** `teacher/edit_test.html`
- **Context:** `{'test': test}`

#### `teacher_delete_test_view` (POST)
- **Logic:** Get test by ID + author, delete, redirect to dashboard.
- **Template:** None (redirect only)

#### `teacher_delete_question_view` (POST)
- **Logic:** Get question by ID, delete, reorder remaining questions (re-number from 1), redirect to `add_questions`.
- **Template:** None (redirect only)

#### `teacher_upload_word_view` (POST)
- **Logic:**
  1. Receive `.docx` file via POST
  2. Call `parse_word_with_gemini()` (AI utility)
  3. For each parsed question, find next empty slot (1-50), create `Question` + 4 `Answer` objects
  4. Redirect to `?q=1` (review mode)
- **Template:** None (redirect only)

#### `student_take_test_view` (GET)
- **Logic:**
  1. Get test by ID
  2. Block if `test.status == 'inactive'`
  3. Load all questions + answers
- **Template:** `student/take_test.html` (skeleton/stub)
- **Context:** `{'test': test, 'active_questions': questions}`

#### `developer_users_view` (GET, POST)
- **Logic:** GET → list all users. POST → change a user's role and subject.
- **Template:** `developer/users.html`
- **Context:** `{'users': users, 'subject_choices': SUBJECT_CHOICES}`

---

## 4. Template-Specific Details

### 4.1 `templates/base.html`
- **Inherited by:** Most public pages (home, profile, courses, results, wallet, finance)
- **Key blocks:**
  - `{% block body %}` — wraps entire page, includes navbar, messages, content, footer, chat
  - `{% block content %}` — main page content
  - `{% block navbar %}` — sticky header with logo, nav links, wallet balance, profile dropdown
  - `{% block extra_head %}` — for additional `<head>` tags
  - `{% block extra_scripts %}` — for additional JS
  - `{% block footer %}` — footer with social links
  - `{% block mobile_nav %}` — bottom mobile navigation bar
  - `{% block chat %}` — floating chat widget

### 4.2 `templates/teacher_base.html`
- **Inherited by:** All teacher pages
- **Not inherited from `base.html`** — standalone layout
- **Key features:** Glassmorphism header, dark mode toggle, profile dropdown with wallet
- **Key blocks:**
  - `{% block header_title %}` — page title in header
  - `{% block content %}` — main content area

### 4.3 `templates/finance_base.html`
- **Inherited by:** Finance dashboard + profile
- **Extends `base.html`** — adds finance-specific sidebar/nav

---

## 5. Context Variables Reference

### Views → Template Context

| View | Variable | Type | Description |
|---|---|---|---|
| `teacher_dashboard_view` | `my_tests` | QuerySet | All tests owned by current teacher |
| | `total_tests` | int | Count of all tests |
| | `active_tests` | int | Count of tests with `is_active=True` |
| `teacher_add_questions_view` | `test` | Test obj | Current test being edited |
| | `filled_orders` | list[int] | Orders (1-50) that have questions |
| | `next_order` | int | Next empty slot (defaults to 1 if all filled) |
| | `editing_question` | Question \| None | Current question being edited |
| | `edit_data` | dict \| None | Question text, image, 4 answers, correct_ans |
| `teacher_edit_test_view` | `test` | Test obj | Current test being edited |
| `teacher_choose_method_view` | `test` | Test obj | Current test |
| `teacher_profile_view` | `subject_choices` | list | SUBJECT_CHOICES from CustomUser |
| `developer_users_view` | `users` | QuerySet | All CustomUser objects |
| | `subject_choices` | list | SUBJECT_CHOICES |
| `student_take_test_view` | `test` | Test obj | Test being taken |
| | `active_questions` | QuerySet | Questions ordered by `order` |
| `wallet_dashboard_view` | `wallet` | Wallet obj | Current user's wallet |
| | `transactions` | QuerySet | Wallet transactions |
| | `total_income` | Decimal | Sum of deposits |
| | `total_expense` | Decimal | Sum of withdrawals + purchases |
| `finance_dashboard_view` | `transactions` | QuerySet | Last 100 transactions |
| `profile_view` | `user` | CustomUser | Current user |
| | `password_form` | Form | Password change/set form |

---

## 6. Models Reference

| Model | Fields | Relationships | Key Methods |
|---|---|---|---|
| `CustomUser` | `user_type`, `unique_id`, `subject`, `google_id`, `phone_number`, `avatar`, `balance`, `is_username_set`, `created_at` | → `Wallet` (1:1, signal) | `save()` auto-generates `unique_id`, clears `subject` for non-teachers |
| `Wallet` | `balance`, `updated_at` | → `CustomUser` (1:1), → `Transaction` (1:N) | `__str__` |
| `Transaction` | `amount`, `transaction_type`, `description`, `created_at` | → `Wallet` (N:1) | `__str__` |
| `Test` | `title`, `author`, `description`, `price`, `cover_image`, `youtube_link`, `status`, `is_active`, `created_at` | → `CustomUser` (N:1), → `Question` (1:N) | `STATUS_CHOICES` |
| `Question` | `test`, `text`, `image`, `order` | → `Test` (N:1), → `Answer` (1:N) | `Meta.ordering = ['order', 'id']` |
| `Answer` | `question`, `text`, `is_correct` | → `Question` (N:1) | `__str__` |

---

## 7. Utility Functions

### `lms/utils.py — parse_word_with_gemini(file_stream)`
- **Input:** A `.docx` file stream
- **Process:**
  1. Extract text from all paragraphs via `python-docx`
  2. Select a random API key from a list of 3 Gemini keys
  3. Send structured prompt to `gemini-flash-lite-latest` requesting JSON output
  4. Prompt enforces LaTeX double-escaping (`\\` → `\\\\`) for JSON compatibility
  5. Clean up markdown code fences (```json)
  6. Parse response with `json.loads()`
- **Output:** `list[dict]` with keys `question`, `a`, `b`, `c`, `d`, `correct` — or `None` on failure
- **Error handling:** Catches all exceptions, prints to console, returns `None`

---

## 8. Frontend Assets & Libraries

| Library | Source | Used In |
|---|---|---|
| Tailwind CSS | CDN (`cdn.tailwindcss.com`) | All templates |
| Font Awesome 6 | CDN (`cdnjs.cloudflare.com`) | Icons throughout |
| Chart.js | CDN (`cdn.jsdelivr.net`) | `home.html`, `wallet_dashboard.html` |
| MathJax 3 | CDN (`cdn.jsdelivr.net`) | All templates (via `base.html`) |
| AOS (Animate On Scroll) | CDN (`unpkg.com`) | Home page animations |
| Google Fonts | `Plus Jakarta Sans` | All templates |

---

## 9. Key Design Patterns & Conventions

### Authentication
- All views decorated with `@login_required`
- Role restrictions checked **manually** with `if request.user.user_type not in [...]`
- No class-based views — all function-based

### Form Handling
- No Django ModelForms — all manual `request.POST.get()` extraction
- Manual validation with `if field and field:`
- CSRF tokens included manually in templates via `{% csrf_token %}`

### Messaging
- Django `messages` framework used throughout
- Auto-dismiss after 4 seconds (JS in `base.html`)
- Styled as green (success) and red (error) banners

### Image Uploads
- Stored in `media/test_covers/`, `media/questions/images/`, `media/avatars/`
- Old images deleted before replacement: `if existing: existing.delete(save=False)`
- No server-side validation of file type or size

### Internationalization
- All UI text in Uzbek (`uz`), including `verbose_name` fields
- No Django i18n support (`makemessages` not configured)

---

## 10. Error Handling Map

| Scenario | Where Handled | Behavior |
|---|---|---|
| Missing required fields | `teacher_add_questions_view` (POST) | Shows error message, stays on same page |
| Invalid test ID | `get_object_or_404(Test, id=test_id)` | Returns 404 |
| Unauthorized role | All teacher views | Redirects to `home` with error message |
| AI parse failure | `teacher_upload_word_view` | Shows warning/error, redirects to `add_questions` |
| User not found for finance | `finance_dashboard_view` (POST) | Shows error, stays on finance dashboard |
| Insufficient balance for withdrawal | `finance_dashboard_view` (POST) | Shows error with current balance |
| Duplicate username | `profile_view` (POST) | Shows error, stays on profile page |
| Password mismatch | `change_password_view` (POST) | Shows error, redirects to profile referrer |

---

## 11. Session & Cookie Configuration

- Dark mode preference stored in `localStorage('theme')`
- No server-side session configuration for theme
- Google authentication uses OAuth2 state parameter (implicitly via Google library)
- Messages stored in Django session, rendered once then dismissed

---

## 12. File & Folder Structure

```
eduprime_new/
├── manage.py
├── requirements.txt
├── check.py                          # Custom debug/test script
├── db.sqlite3                        # SQLite database
├── FULL_PROJECT_MAP.md
├── PROJECT_ANALYSIS.md
│
├── config/                           # Django project config
│   ├── settings.py
│   ├── urls.py                       # Root URL conf (includes 'lms/', 'users/', admin)
│   ├── wsgi.py
│   └── asgi.py
│
├── lms/                              # Main LMS app (teacher + student logic)
│   ├── models.py                     # Test, Question, Answer
│   ├── views.py                      # 12 view functions (all in one file)
│   ├── urls.py                       # 12 URL patterns
│   ├── utils.py                      # Gemini AI parsing
│   ├── admin.py
│   ├── apps.py
│   └── migrations/                   # 8 migrations
│
├── users/                            # Auth + public app
│   ├── models.py                     # CustomUser, Wallet, Transaction
│   ├── views.py                      # 16 view functions
│   ├── urls.py                       # 14 URL patterns
│   ├── forms.py                      # CustomPasswordChangeForm, CustomSetPasswordForm
│   ├── admin.py
│   └── migrations/                   # 8 migrations
│
├── templates/
│   ├── base.html                     # Main layout (public)
│   ├── teacher_base.html             # Teacher layout (independent)
│   ├── finance_base.html             # Finance layout (extends base.html)
│   ├── home.html, login.html, ...
│   ├── teacher/                      # 7 templates for teacher panel
│   ├── student/                      # 1 template (skeleton)
│   └── developer/                    # 1 template (user management)
│
└── media/
    ├── avatars/                      # User profile pictures
    └── questions/images/             # Question images
```

---

*Generated: 2026-06-17 | Django 5.x | Python 3.13*