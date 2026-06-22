# Project Audit & Architecture Analysis — EduPrime LMS

## 1. Current System State

The EduPrime LMS is a Django-based platform for creating, managing, and taking standardized (DTM-style) tests. Currently the **Teacher module is fully functional**, while the **Student module** has only a skeleton (`/test/<id>/take/` route with a static template).

### Successfully Built (Teacher Module)

| Feature | Status | Notes |
|---|---|---|
| User auth (Google SSO, email, role-based) | ✅ | `CustomUser` with roles: student, teacher, finance, admin, superadmin |
| Test CRUD | ✅ | Create, edit, delete with cover image, price, status |
| 50-question grid (Test Map) | ✅ | Hexagon grid with filled/empty indicators |
| Manual question entry | ✅ | Per-slot form with save & next/exit |
| AI Word upload (Gemini) | ✅ | Parses `.docx`, fills empty slots, LaTeX conversion |
| YouTube link per test | ✅ | Optional video solution link |
| Test status toggle | ✅ | Active/Inactive at test level |
| Wallet & Transactions | ✅ | Deposit, withdrawal, purchase tracking |
| Finance dashboard | ✅ | Transaction management |
| Developer user management | ✅ | Role/subject assignment |

### Not Yet Built (Student Module)

- Live test-taking interface (timer, question navigation)
- Answer submission & scoring
- Results dashboard
- Test purchase flow
- Student profile & history

---

## 2. Database Architecture

### Entity-Relationship Map (Text-Based)

```
CustomUser (Django AbstractUser)
│
├── user_type: str          [student|teacher|finance|admin|superadmin]
├── unique_id: str          [8-digit auto-generated]
├── subject: str            [teacher specialisation]
├── google_id: str          [SSO identifier]
├── phone_number: str
├── avatar: ImageField
├── balance: Decimal
├── is_username_set: bool
└── created_at: DateTime
    │
    ├── 1:1  Wallet
    │       ├── balance: Decimal
    │       └── updated_at: DateTime
    │           │
    │           └── 1:N  Transaction
    │                   ├── amount: Decimal
    │                   ├── transaction_type: [deposit|withdrawal|purchase]
    │                   └── description: str
    │
    └── 1:N  Test (as author)
            ├── title: str
            ├── description: text
            ├── price: Decimal
            ├── cover_image: ImageField
            ├── youtube_link: URL (nullable)
            ├── status: [active|inactive]
            ├── is_active: bool
            └── created_at: DateTime
                │
                └── 1:N  Question
                        ├── text: text (supports LaTeX with $...$)
                        ├── image: ImageField (nullable)
                        └── order: int (1-50)
                            │
                            └── 1:N  Answer
                                    ├── text: str
                                    └── is_correct: bool
```

### Key Relationships

- `CustomUser` → `Test` (author): One-to-Many
- `Test` → `Question`: One-to-Many (cascade delete)
- `Question` → `Answer`: One-to-Many (cascade delete)
- `CustomUser` → `Wallet`: One-to-One (auto-created via signal)
- `Wallet` → `Transaction`: One-to-Many

### Missing Models for Student Module

- `TestAttempt` — tracks a student's attempt at a test
- `StudentAnswer` — stores each answer a student selected
- `TestResult` — computed score summary per attempt

---

## 3. Code Quality & UX

### Strengths

- **Tailwind CSS glassmorphism UI**: Consistent, modern design with dark mode support and smooth animations.
- **MathJax integration**: Configured for inline `$...$` and display `$$...$$` math rendering.
- **Gemini AI prompt**: Well-structured with explicit LaTeX double-escaping instructions for JSON compatibility.
- **Google SSO ready**: Provided via allauth with Google ID field.
- **Role-based access control**: `user_type` checks in every view.
- **Wallet system**: Auto-created on user registration via signal; transaction history.

### Areas for Improvement

- **Manual form handling**: Views use `request.POST.get()` instead of Django ModelForms — increases boilerplate and risks of missing field validation.
- **No CSRF on delete buttons**: Some delete forms need verification they have `{% csrf_token %}`.
- **Error visibility**: The `question_text` validation failure (silent) was fixed, but other manual validations may still silently fail.
- **Hardcoded limits**: The 50-question limit is hardcoded in views and templates; should be a model constant.
- **Template duplication**: `set`-up logic for grid rendering exists in both `add_questions.html` and `take_test.html`.
- **No database-level constraints**: `order` field (1-50) is enforced only in Python, not at the DB level.

---

## 4. Technical Debt & Vulnerabilities

### Critical Issues

| Issue | Location | Risk | Fix |
|---|---|---|---|
| API keys exposed in source code | `lms/utils.py:8-11` | 🔴 **HIGH** — anyone with repo access can use them | Move to `settings.py` → environment variables |
| AI keys are Gemini-specific; no fallback if all rate-limited | `lms/utils.py:13-16` | 🟡 MEDIUM — upload breaks silently | Add retry with exponential backoff |
| Question delete reorder logic modifies all orders | `lms/views.py:321-334` | 🟡 MEDIUM — may cause conflicts if concurrent | Add `select_for_update()` or F() expressions |
| `is_active` (Boolean) and `status` (CharField) coexist on Test | `lms/models.py:16-17` | 🟡 MEDIUM — redundant; one should be deprecated | Remove `is_active`, use `status` exclusively |
| Hardcoded `subject_choices` in two places | `users/models.py`, `users/forms.py` | 🟡 MEDIUM — can diverge | Define once, import everywhere |

### Security Concerns

| Issue | Severity | Notes |
|---|---|---|
| `@login_required` present on all views | ✅ Good | No anonymous access |
| Role checks per view | ✅ Good | `if request.user.user_type not in [...]` |
| Image uploads validated by `accept="image/*"` | 🟡 MEDIUM | Client-side only; server should validate `content_type` |
| File upload in Word parsing | 🟡 MEDIUM | No file size or type validation server-side |
| No rate limiting on AI upload | 🟢 LOW | Could exhaust API quota quickly |

### Code Smells

- **`lms/views.py` (392 lines)**: Single file with 12+ views; should be split into `teacher_views.py`, `student_views.py`, etc.
- **Inconsistent pluralisation**: `teacher_add_questions_view` vs `teacher_edit_test_view` (some use singular, some plural).
- **URL patterns mix namespaces**: `lms:create_test` and `lms:take_test` — no clear prefix for teacher vs student.
- **Magic numbers**: `50` appears ~20 times across views and templates.

---

## 5. Roadmap for Student Module

### Prerequisites Before Building Student Interface

#### 1. Housekeeping & Refactoring

- [ ] **Extract API keys** to environment variables via `settings.py`
- [ ] **Consolidate `is_active` + `status`** — remove `is_active`, use `status` field everywhere
- [ ] **Add `MAX_QUESTIONS` constant** to `Test` model (e.g., `MAX_QUESTIONS = 50`)
- [ ] **Create new models** — `TestAttempt`, `StudentAnswer`, `TestResult`
- [ ] **Split `lms/views.py`** into `teacher_views.py`, `student_views.py`, `common_views.py`
- [ ] **Split `lms/urls.py`** into separate `teacher_urls.py`, `student_urls.py`, `common_urls.py`

#### 2. Essential New Models (Detailed)

```
TestAttempt
├── student: FK → CustomUser
├── test: FK → Test
├── started_at: DateTime (auto_now_add)
├── completed_at: DateTime (nullable)
├── score: int (nullable, computed on submit)
└── is_passed: bool (nullable)

StudentAnswer
├── attempt: FK → TestAttempt
├── question: FK → Question
├── selected_answer: FK → Answer
└── is_correct: bool (pre-computed)

TestResult (summary view or computed property)
├── attempt: OneToOne → TestAttempt
├── total_questions: int
├── correct_count: int
├── incorrect_count: int
├── unanswered_count: int
├── percentage: float
└── graded_at: DateTime
```

#### 3. Student Views Needed

- [ ] `available_tests_view` — list active tests with price/filter/search
- [ ] `test_purchase_view` — handle payment or deduct from wallet
- [ ] `take_test_view` — **core exam interface** with:
  - Timer (countdown from exam duration)
  - Question-by-question navigation
  - Answered/unanswered tracking
  - Auto-submit on timer expiry
- [ ] `submit_test_view` — compute score, save result
- [ ] `test_result_view` — show score, correct answers, video solutions
- [ ] `student_history_view` — past attempts with stats

#### 4. Student Templates Needed

- [ ] `student/dashboard.html` — test listing, filters
- [ ] `student/take_test.html` — **full rewrite** of the current skeleton with:
  - Sticky timer header
  - Question display with MathJax rendering
  - A/B/C/D radio button selection
  - Question grid (answered/current/unanswered)
  - Submit confirmation modal
- [ ] `student/results.html` — score breakdown, correct answers, YouTube link
- [ ] `student/history.html` — paginated list of past results

#### 5. Key Integration Points

- **Wallet integration**: Deduct `test.price` from student wallet on test start
- **Status check**: Only allow access to tests where `test.status == 'active'`
- **MathJax re-render**: After loading each question, call `MathJax.typesetPromise()` for LaTeX rendering
- **Timer**: Store start time in `TestAttempt.started_at`, enforce deadline server-side on submit
- **Prevent re-taking**: Check if `TestAttempt` exists for this student+test; block if already completed

---

## Summary

The Teacher module is robust, well-styled, and functionally complete. The foundation (models, auth, AI parsing, wallet) is solid. The main technical debts are exposed API keys, single-view-file architecture, and a redundant `is_active` field. The Student module needs 4 new models, 6 new views, 4 new templates, and careful integration with the timer, scoring, and wallet systems.

File generated: 2026-06-17