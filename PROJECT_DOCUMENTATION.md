# ANTREP AI Engagement Engine — Complete Project Documentation

**Version:** 1.0.0  
**Framework:** FastAPI (Python)  
**Database:** SQLite via SQLAlchemy ORM  
**Server:** Uvicorn (ASGI)  
**Date:** 2026-05-26

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Directory Structure](#2-directory-structure)
3. [Technology Stack](#3-technology-stack)
4. [Entry Point — main.py](#4-entry-point--mainpy)
5. [Configuration — config.py & .env](#5-configuration--configpy--env)
6. [Database Setup — database.py](#6-database-setup--databasepy)
7. [Data Models (ORM Layer)](#7-data-models-orm-layer)
8. [Schemas (Pydantic Validation)](#8-schemas-pydantic-validation)
9. [Services (Business Logic)](#9-services-business-logic)
10. [Providers (Email Abstraction)](#10-providers-email-abstraction)
11. [API Routes (Endpoints)](#11-api-routes-endpoints)
12. [Complete Workflow Walkthroughs](#12-complete-workflow-walkthroughs)
13. [Test Suite](#13-test-suite)
14. [Workers (Async Tasks)](#14-workers-async-tasks)
15. [Sample Data](#15-sample-data)
16. [Error Handling Strategy](#16-error-handling-strategy)
17. [Running the Project](#17-running-the-project)
18. [Future Enhancements](#18-future-enhancements)
19. [Quick Reference — All File Paths](#19-quick-reference--all-file-paths)

---

## 1. Project Overview

The **ANTREP AI Engagement Engine** is a backend API system designed to manage investor outreach campaigns for a deal-flow business. It handles the entire lifecycle of an outreach campaign — from importing a campaign with recipients and templates, through approval workflows, email delivery, webhook event tracking, reply classification, follow-up sequencing, and analytics reporting.

### Core Business Purpose

- Import structured campaign data (deals, investors, email templates) from an external system
- Route messages through an approval workflow before sending
- Send emails via configurable providers (SendGrid, simulation, or future: Gmail/Mailgun/SES/Microsoft 365)
- Track engagement events (opens, clicks, replies, bounces) via webhooks
- Classify investor replies and detect objections automatically
- Trigger follow-up tasks based on sequence rules
- Provide metrics and analytics per campaign

---

## 2. Directory Structure

```
engagement_engine/
│
├── main.py                          # FastAPI app entry point
├── config.py                        # App settings loaded from .env
├── database.py                      # SQLAlchemy engine + session factory
├── requirements.txt                 # Python package dependencies
├── .env                             # Environment variables (API keys, DB URL)
├── README.md                        # High-level project README
├── engagement.db                    # Primary SQLite database (auto-created)
├── test.db                          # Separate test database
│
├── models/                          # SQLAlchemy ORM table definitions
│   ├── __init__.py
│   ├── campaign.py                  # Campaign table
│   ├── recipient.py                 # CampaignRecipient table
│   ├── message.py                   # CampaignMessage table
│   ├── event.py                     # CampaignEvent, ProviderWebhookEvent, SuppressionList
│   ├── sequence.py                  # CampaignSequenceStep table
│   ├── objection.py                 # Objection table
│   ├── task.py                      # DealTask table
│   └── audit_log.py                 # AuditLog table
│
├── schemas/                         # Pydantic models for request/response validation
│   ├── __init__.py
│   ├── campaign_input_schema.py     # Campaign import payload schema
│   ├── campaign_create_schema.py    # Campaign creation (from Matching Engine shortlist)
│   ├── webhook_schema.py            # Webhook event payload schema
│   ├── objection_schema.py          # Objection create/response/suggest schemas
│   └── setting_schema.py            # SystemSetting create/update/response schemas
│
├── services/                        # Business logic layer
│   ├── __init__.py
│   ├── campaign_import_service.py   # Import full campaign from JSON payload
│   ├── campaign_creation_service.py # Create campaign from Matching Engine shortlist
│   ├── approval_service.py          # Message and campaign approval/rejection
│   ├── email_sender_service.py      # Orchestrate email sending via providers
│   ├── whatsapp_sender_service.py   # Orchestrate WhatsApp sending via Twilio
│   ├── webhook_service.py           # Process incoming webhook events
│   ├── reply_classifier_service.py  # Classify replies, detect objections
│   ├── template_render_service.py   # Render Jinja2 email templates
│   ├── reminder_service.py          # Follow-up checks, draft messages & tasks
│   ├── analytics_service.py         # Campaign metrics aggregation
│   └── crm_sync_service.py          # CRM integration (via connectors/crm_connector.py)
│
├── providers/                       # Email/WhatsApp provider abstraction layer
│   ├── __init__.py
│   ├── base_email_provider.py       # Abstract base class for email providers
│   ├── base_whatsapp_provider.py    # Abstract base class for WhatsApp providers
│   ├── simulation_provider.py       # Test/demo email provider (no real send)
│   ├── sendgrid_provider.py         # SendGrid implementation (fully working)
│   ├── resend_provider.py           # Resend implementation (fully working)
│   ├── whatsapp_twilio_provider.py  # Twilio WhatsApp implementation (fully working)
│   ├── gmail_provider.py            # Gmail stub (future)
│   ├── mailgun_provider.py          # Mailgun stub (future)
│   ├── ses_provider.py              # AWS SES stub (future)
│   └── microsoft_graph_provider.py  # Microsoft Outlook stub (future)
│
├── connectors/                      # External CRM integration
│   └── crm_connector.py             # sync_deal_activity() — placeholder/logging only
│
├── routes/                          # FastAPI route handlers (controllers)
│   ├── __init__.py
│   ├── campaigns.py                 # Campaign create/import/approve/launch (email + WhatsApp)
│   ├── messages.py                  # Message approve/reject
│   ├── webhooks.py                  # Receive email + WhatsApp (Twilio) events
│   ├── analytics.py                 # Metrics endpoints
│   ├── objections.py                # Reply logging, objection CRUD & suggestions
│   └── settings.py                  # Global system settings (e.g. auto_send)
│
├── tests/                           # Pytest test suite
│   ├── __init__.py
│   ├── conftest.py                  # Test DB setup and fixtures
│   ├── test_campaign_import.py
│   ├── test_template_rendering.py
│   ├── test_webhook_mapping.py
│   ├── test_sending_simulation.py
│   └── test_followup_rules.py
│
├── workers/                         # Async Celery task stubs (future)
│   ├── __init__.py
│   ├── celery_app.py
│   ├── send_email_worker.py
│   ├── followup_worker.py
│   └── analytics_worker.py
│
├── sample_data/
│   └── engagement_engine_input.json # Sample campaign import payload
│
└── engage/                          # Python virtual environment
```

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Web Framework | FastAPI | HTTP routing, dependency injection, OpenAPI docs |
| ASGI Server | Uvicorn | Runs the FastAPI app |
| ORM | SQLAlchemy | Database schema definition and queries |
| Database | SQLite | Lightweight file-based SQL storage |
| Validation | Pydantic | Request/response schema enforcement |
| Email (live) | SendGrid | Production email delivery |
| Email (test) | Simulation Provider | Local testing without real email |
| Templates | Jinja2 | Dynamic email body rendering |
| Testing | Pytest + HTTPX | Test runner and HTTP client |
| Async Tasks | Celery (planned) | Background email sending and scheduling |

---

## 4. Entry Point — main.py

**File:** `main.py`

This is where the FastAPI application is assembled and started.

### What it does step by step:

1. **Creates all database tables** — calls `Base.metadata.create_all(bind=engine)` on startup so all ORM models are automatically synced to SQLite.
2. **Creates the FastAPI app** — with title and version from settings.
3. **Adds CORS middleware** — allows all origins (`*`), all methods, all headers. This enables frontend applications or external services to make requests.
4. **Registers all route modules** — includes routers from `campaigns`, `messages`, `webhooks`, `analytics`, and `objections`.
5. **Defines a health check** — `GET /` returns `{"status": "ok", "service": "ANTREP AI Engagement Engine"}`.

### How to run:

```bash
uvicorn main:app --reload
```

The `--reload` flag watches for file changes and restarts automatically during development.  
Once running, interactive API docs are available at: `http://localhost:8000/docs`

---

## 5. Configuration — config.py & .env

**File:** `config.py`

Uses `pydantic-settings` to load environment variables from `.env` file and expose them as a typed settings object.

### All configuration keys (current `config.py`):

| Setting | Default | Purpose | Required? |
|---|---|---|---|
| `PROJECT_NAME` | `"ANTREP AI Engagement Engine"` | App title shown in docs | No |
| `VERSION` | `"1.0.0"` | App version | No |
| `DATABASE_URL` | `"sqlite:///./engagement.db"` | SQLite database path | No |
| `EMAIL_PROVIDER` | `"simulation"` | Which provider to use: `"simulation"`, `"sendgrid"`, or `"resend"` | No |
| `SENDGRID_API_KEY` | `None` | SendGrid API key (starts with `SG.`) | Only if `EMAIL_PROVIDER=sendgrid` |
| `SENDGRID_FROM_EMAIL` | (used in provider as `support@antrep.ai`) | Verified SendGrid sender address | Only if using SendGrid |
| `SENDGRID_FROM_NAME` | (used in provider as `Antrep Invest`) | Display name for SendGrid emails | Only if using SendGrid |
| `RESEND_API_KEY` | `None` | Resend API key (starts with `re_`) | Only if `EMAIL_PROVIDER=resend` |
| `RESEND_FROM_EMAIL` | `"support@antrep.ai"` | Verified Resend sender address | Only if using Resend |
| `RESEND_FROM_NAME` | `"Antrep Invest"` | Display name for Resend emails | Only if using Resend |
| `TWILIO_ACCOUNT_SID` | `None` | Twilio account SID | Only for WhatsApp sending |
| `TWILIO_AUTH_TOKEN` | `None` | Twilio auth token (secret) | Only for WhatsApp sending |
| `TWILIO_WHATSAPP_FROM` | `None` | WhatsApp sender, e.g. `whatsapp:+14155238886` | Only for WhatsApp sending |
| `MAILGUN_API_KEY` | `None` | Reserved for future Mailgun provider | Not used yet |
| `MAILGUN_DOMAIN` | `None` | Reserved for future Mailgun provider | Not used yet |
| `AWS_ACCESS_KEY_ID` | `None` | Reserved for future AWS SES provider | Not used yet |
| `AWS_SECRET_ACCESS_KEY` | `None` | Reserved for future AWS SES provider | Not used yet |
| `AWS_REGION` | `None` | Reserved for future AWS SES provider | Not used yet |
| `TRACKING_DOMAIN` | `"http://localhost:8000"` | Base URL used in tracking pixel/click links | No |

### .env file (current structure — values redacted):

```env
PROJECT_NAME=ANTREP AI Engagement Engine
DATABASE_URL=sqlite:///./engagement.db

EMAIL_PROVIDER=sendgrid          # simulation | sendgrid | resend

SENDGRID_API_KEY=SG.********************************
SENDGRID_FROM_EMAIL=support@antrep.ai
SENDGRID_FROM_NAME=Antrep Invest

RESEND_API_KEY=re_********************
RESEND_FROM_EMAIL=support@antrep.ai
RESEND_FROM_NAME=Antrep Invest

TWILIO_ACCOUNT_SID=AC********************************
TWILIO_AUTH_TOKEN=********************************
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

TRACKING_DOMAIN=https://engage.antrep.ai
```

**To switch providers:** set `EMAIL_PROVIDER` to `simulation` (no keys needed, fakes a successful send), `sendgrid` (requires `SENDGRID_API_KEY`), or `resend` (requires `RESEND_API_KEY`). WhatsApp sending always requires the three `TWILIO_*` values regardless of `EMAIL_PROVIDER`.

### ⚠️ Security note

Your current `.env` contains **live SendGrid and Resend API keys** committed to the working directory (and `git status` shows it staged in this repo). Make sure `.env` is listed in `.gitignore` so it is never pushed to a remote, and rotate these keys if they have ever been pushed publicly:
- SendGrid key (starts with `SG.`)
- Resend key (starts with `re_`)
- Twilio credentials (currently placeholder values — replace with real ones only when ready to send WhatsApp messages)

---

## 6. Database Setup — database.py

**File:** `database.py`

Configures SQLAlchemy with SQLite.

### Key components:

- **`engine`** — SQLAlchemy engine connected to the SQLite database file specified by `DATABASE_URL`. The `connect_args={"check_same_thread": False}` is required for SQLite in a multithreaded FastAPI context.
- **`SessionLocal`** — Session factory. Each request creates a new session and closes it when done.
- **`Base`** — Declarative base class. All ORM models inherit from this so SQLAlchemy knows about them.
- **`get_db()`** — FastAPI dependency function. Opens a DB session for a request and ensures it is closed afterward (via `finally` block). Injected into route handlers via `Depends(get_db)`.

---

## 7. Data Models (ORM Layer)

All database tables are defined in `models/`. Each model class inherits from `Base` and maps to a SQLite table.

---

### 7.1 Campaign — `models/campaign.py`

**Table:** `campaigns`  
Represents a full investor outreach campaign for a single deal.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `campaign_id` | String, unique, indexed | External identifier (e.g., `camp_001`) |
| `deal_id` | String | Parent deal identifier from deal-flow system |
| `company_name` | String | The company being marketed to investors |
| `sector` | String | Industry sector (e.g., Technology) |
| `sub_sector` | String | Specific industry (e.g., AI Software) |
| `campaign_type` | String | Type of outreach (e.g., M&A Buy-Side) |
| `transaction_type` | String | Deal type (M&A, Partnership, etc.) |
| `deal_stage` | String | Stage in deal lifecycle (e.g., Initial Outreach) |
| `status` | String | `draft` → `approved` → `running` → `completed` / `paused` |
| `primary_owner_name` | String | Primary ANTREP team member managing campaign |
| `review_owner_name` | String | Reviewer who approves messages |
| `sender_name` | String | Display name for outbound emails |
| `sender_email` | String | From email address |
| `created_at` | DateTime (TZ) | Creation timestamp |
| `updated_at` | DateTime (TZ) | Last modification timestamp |

**Relationships:** `recipients` (one-to-many), `messages` (one-to-many), `sequence_steps` (one-to-many), `events` (one-to-many)

---

### 7.2 CampaignRecipient — `models/recipient.py`

**Table:** `campaign_recipients`  
Represents a single investor contact targeted by a campaign.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `recipient_id` | String, unique, indexed | External identifier (e.g., `rec_001`) |
| `campaign_id` | ForeignKey → campaigns | Parent campaign |
| `investor_id` | String | External investor organization ID |
| `investor_name` | String | Name of the firm (e.g., Sequoia Capital) |
| `investor_type` | String | Firm type: VC, PE, Family Office, etc. |
| `contact_name` | String | Individual contact person |
| `contact_email` | String | Contact's email address |
| `contact_linkedin_url` | String | LinkedIn profile for LinkedIn outreach |
| `location` | String | Geographic location |
| `priority` | String | Priority tier: High / Medium / Low |
| `fit_score` | Float | AI-generated matching score (0.0 to 1.0) |
| `fit_reason` | String | Why this investor matches the deal |
| `current_status` | String | `not_contacted` → `contacted` → `replied` → `positive_reply` / `negative_reply` / `bounced` / `unsubscribed` |
| `owner` | String | ANTREP team member responsible for this contact |
| `tags_json` | JSON | Array of string tags (e.g., `["ai", "growth"]`) |
| `created_at` | DateTime (TZ) | Creation timestamp |
| `updated_at` | DateTime (TZ) | Last modification timestamp |

**Relationships:** `campaign`, `messages`, `events`

---

### 7.3 CampaignMessage — `models/message.py`

**Table:** `campaign_messages`  
Represents a single email message drafted for a recipient.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `message_id` | String, unique, indexed | External identifier (e.g., `msg_001`) |
| `campaign_id` | ForeignKey → campaigns | Parent campaign |
| `recipient_id` | ForeignKey → campaign_recipients | Target recipient |
| `channel` | String | Communication channel: `email` or `linkedin` |
| `message_type` | String | `initial_outreach`, `follow_up_1`, `follow_up_2`, etc. |
| `subject` | String | Email subject line |
| `body` | Text | Email body (HTML or plain text) |
| `status` | String | `draft` → `pending_approval` → `approved` / `rejected` → `sent` / `failed` |
| `requires_approval` | Boolean | Whether human approval is required before sending |
| `approved_by` | String | Actor (user ID) who approved it |
| `approved_at` | DateTime | When it was approved |
| `provider` | String | Which provider sent it: `sendgrid`, `simulation`, etc. |
| `provider_message_id` | String, indexed | ID returned by the email provider (for webhook matching) |
| `sent_at` | DateTime | When it was sent |
| `opened_at` | DateTime | When recipient first opened it |
| `clicked_at` | DateTime | When recipient first clicked a link |
| `replied_at` | DateTime | When recipient replied |
| `bounced_at` | DateTime | When it bounced |
| `tracking_json` | JSON | Raw tracking metadata |
| `attachments_json` | JSON | List of attachment objects |
| `created_at` | DateTime (TZ) | Creation timestamp |
| `updated_at` | DateTime (TZ) | Last modification timestamp |

**Relationships:** `campaign`, `recipient`, `events`

---

### 7.4 CampaignEvent — `models/event.py`

**Table:** `campaign_events`  
An immutable audit trail of every significant event in a campaign.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `campaign_id` | ForeignKey → campaigns | Parent campaign |
| `recipient_id` | ForeignKey (nullable) | Recipient involved (if applicable) |
| `message_id` | ForeignKey (nullable) | Message involved (if applicable) |
| `event_type` | String | `email_sent`, `email_opened`, `link_clicked`, `reply_received`, `crm_stage_updated` |
| `event_source` | String | `simulation`, `sendgrid`, `webhook`, `crm`, etc. |
| `event_payload_json` | JSON | Raw event data for debugging or replay |
| `occurred_at` | DateTime | When the event happened |

**Relationships:** `campaign`, `recipient`, `message`

---

### 7.5 ProviderWebhookEvent — `models/event.py`

**Table:** `provider_webhook_events`  
Stores every raw webhook payload received from email providers before processing.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `provider` | String | Source provider: `sendgrid`, `simulation`, etc. |
| `raw_payload_json` | JSON | Exact payload received |
| `processed` | String | `pending` → `success` / `failed` |
| `created_at` | DateTime | When webhook was received |

---

### 7.6 SuppressionList — `models/event.py`

**Table:** `suppression_list`  
Tracks email addresses that must not receive outreach.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `email` | String, unique, indexed | Suppressed email address |
| `reason` | String | `bounce`, `unsubscribe`, `manual` |
| `source` | String | Where the suppression came from |
| `created_at` | DateTime | When suppression was added |

---

### 7.7 CampaignSequenceStep — `models/sequence.py`

**Table:** `campaign_sequence_steps`  
Defines the automated follow-up sequence for a campaign.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `sequence_id` | String | Identifier grouping steps together |
| `campaign_id` | ForeignKey → campaigns | Parent campaign |
| `step_number` | Integer | Order in the sequence (1, 2, 3...) |
| `day_offset` | Integer | Days after previous step to trigger this step |
| `channel` | String | `email` or `linkedin` |
| `action_type` | String | `send_message` or `task` |
| `template_type` | String | Which template to use: `follow_up_1`, `follow_up_2`, etc. |
| `condition` | String | When to trigger: `no_reply`, `always`, etc. |
| `owner_type` | String | Who executes: `sender`, `reviewer`, etc. |
| `requires_manual_approval` | Boolean | Whether manual approval is required before this step fires |

**Relationship:** `campaign`

---

### 7.8 Objection — `models/objection.py`

**Table:** `objections`  
Records investor objections detected in replies for follow-up handling.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `campaign_id` | ForeignKey → campaigns | Parent campaign |
| `recipient_id` | ForeignKey → campaign_recipients | Recipient who raised objection |
| `objection_text` | Text | Full text of the objection |
| `objection_type` | String | Category: `ticket_size`, `timing`, `valuation` |
| `suggested_response` | Text | Suggested reply drafted by the system |
| `status` | String | `pending` → `resolved` / `dismissed` |
| `created_at` | DateTime | When objection was recorded |

---

### 7.9 DealTask — `models/task.py`

**Table:** `deal_tasks`  
Tasks created for human team members during the campaign (e.g., "Send LinkedIn message to X").

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `deal_id` | String | Deal this task is associated with |
| `campaign_id` | ForeignKey (nullable) | Related campaign (if any) |
| `recipient_id` | ForeignKey (nullable) | Related recipient (if any) |
| `title` | String | Task title |
| `description` | Text | Detailed task description |
| `owner` | String | Who should complete the task |
| `due_at` | DateTime | Task due date |
| `status` | String | `open` → `in_progress` → `completed` / `canceled` |
| `created_at` | DateTime | When task was created |

---

### 7.10 AuditLog — `models/audit_log.py`

**Table:** `audit_logs`  
Immutable log of all significant system and user actions for compliance and debugging.

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment primary key |
| `actor` | String | Who performed the action: user ID or `"system"` |
| `action` | String | What happened: `campaign_imported`, `message_approved`, `campaign_launched`, etc. |
| `resource_type` | String | What was affected: `campaign`, `message`, `recipient` |
| `resource_id` | String | ID of the affected resource |
| `metadata_json` | JSON | Additional context (before/after values, etc.) |
| `created_at` | DateTime | When the action occurred |

---

## 8. Schemas (Pydantic Validation)

Schemas are used to validate incoming API request bodies before they reach service logic. They live in `schemas/`.

---

### 8.1 CampaignInputSchema — `schemas/campaign_input_schema.py`

This is the main payload format for importing a campaign. It is structured as a deeply nested object.

#### Top-level fields:

- **`campaign_info`** (CampaignInfo object) — Campaign metadata
- **`recipients`** (list of RecipientInfo) — Target investors
- **`messages`** (list of MessageInfo) — Email templates for each recipient
- **`sequence_steps`** (list of SequenceStep) — Automated follow-up rules
- **`message_variants`** (optional) — A/B test variants
- **`assets`** (optional) — Supporting documents
- **`reply_handling_context`** (optional) — Rules for classifying replies
- **`crm_mapping`** (optional) — CRM field mappings
- **`analytics_config`** (optional) — Custom metrics settings

#### Nested: CampaignInfo

```
campaign_id, deal_id, company_name, sector, sub_sector,
campaign_type, transaction_type, deal_stage, status,
primary_owner_name, review_owner_name, sender_name, sender_email
```

#### Nested: RecipientInfo

```
recipient_id, investor_id, investor_name, investor_type,
contact_name, contact_email, contact_linkedin_url,
location, priority, fit_score, fit_reason, owner, tags
```

#### Nested: MessageInfo

```
message_id, recipient_id, channel, message_type,
subject, body, requires_approval
```

#### Nested: SequenceStep

```
sequence_id, step_number, day_offset, channel,
action_type, template_type, condition,
owner_type, requires_manual_approval
```

---

### 8.2 WebhookPayload — `schemas/webhook_schema.py`

Validates incoming webhook events from email providers.

```
event_type:          "open", "click", "reply", "bounce", "unsubscribe"
provider_message_id: The provider's message ID (to look up the message in our DB)
timestamp:           Optional ISO timestamp string
recipient_email:     Optional email address
raw_data:            Optional dict with additional provider-specific fields
```

---

## 9. Services (Business Logic)

All services are pure Python functions that accept a SQLAlchemy session (`db`) and return dictionaries. They contain no HTTP logic — that belongs in routes.

---

### 9.1 Campaign Import Service — `services/campaign_import_service.py`

**Function:** `import_campaign(db, payload: CampaignInputSchema) -> dict`

**Purpose:** Takes a validated campaign input payload and persists everything to the database.

**Step-by-step process:**

1. Check if `campaign_id` already exists. If so, return `{"status": "error", "message": "Campaign already exists"}`.
2. Extract `campaign_info` and create a `Campaign` record with `status="draft"`.
3. Iterate over `recipients` list. For each recipient:
   - Create a `CampaignRecipient` record.
   - Store in `recipient_map` dictionary keyed by `recipient_id` for quick lookup.
4. Iterate over `messages` list. For each message:
   - Look up the recipient via `recipient_map`.
   - Create a `CampaignMessage` record with `status="draft"`.
5. Iterate over `sequence_steps`. For each step:
   - Create a `CampaignSequenceStep` record.
6. Create an `AuditLog` entry: `action="campaign_imported"`.
7. Commit database transaction.
8. Return `{"campaign_id": ..., "recipient_count": ..., "message_count": ..., "status": "draft"}`.

**Error handling:** Catches `IntegrityError` (duplicate data) and rolls back.

---

### 9.2 Approval Service — `services/approval_service.py`

**Purpose:** Manages the human approval workflow for messages and campaigns.

#### `approve_message(db, message_id, actor) -> dict`

1. Look up message by `message_id`. Return 404 if not found.
2. Set `message.status = "approved"`.
3. Set `message.approved_by = actor` and `message.approved_at = now()`.
4. Create `AuditLog` entry: `action="message_approved"`.
5. Commit and return `{"status": "success"}`.

#### `reject_message(db, message_id, actor) -> dict`

1. Look up message by `message_id`. Return 404 if not found.
2. Set `message.status = "rejected"`.
3. Create `AuditLog` entry: `action="message_rejected"`.
4. Commit and return `{"status": "success"}`.

#### `approve_campaign(db, campaign_id, actor) -> dict`

1. Look up campaign by `campaign_id`. Return 404 if not found.
2. Query all messages for this campaign that `requires_approval = True`.
3. Check if any message has `status != "approved"`. If so, return `{"status": "error", "message": "Not all messages are approved"}`.
4. Set `campaign.status = "approved"`.
5. Create `AuditLog` entry: `action="campaign_approved"`.
6. Commit and return `{"status": "success"}`.

---

### 9.3 Email Sender Service — `services/email_sender_service.py`

**Function:** `launch_campaign_simulation(db, campaign_id) -> dict`

**Purpose:** Sends all initial outreach emails for an approved campaign.

**Step-by-step process:**

1. Look up campaign. If not found or not `approved`, return error.
2. Determine provider: check `settings.EMAIL_PROVIDER`.
   - `"sendgrid"` → instantiate `SendGridProvider`
   - anything else → instantiate `SimulationProvider`
3. Find all recipients where `current_status = "not_contacted"`.
4. For each recipient:
   a. Find the message with `message_type = "initial_outreach"` for this recipient.
   b. If no message found, skip.
   c. Call `provider.send_email(to_email, subject, html_body, text_body, metadata)`.
   d. If response `status = "sent"`:
      - Update `message.status = "sent"`.
      - Set `message.sent_at = now()`.
      - Set `message.provider = provider.get_provider_name()`.
      - Set `message.provider_message_id = response["provider_message_id"]`.
      - Update `recipient.current_status = "contacted"`.
      - Create `CampaignEvent` with `event_type = "email_sent"`.
   e. If response `status = "failed"`:
      - Update `message.status = "failed"`.
5. Update `campaign.status = "running"`.
6. Create `AuditLog` entry: `action="campaign_launched"`.
7. Commit and return `{"status": "success", "messages_sent": N}`.

---

### 9.4 Webhook Service — `services/webhook_service.py`

**Function:** `process_webhook_event(db, event_type, provider_message_id, raw_data) -> dict`

**Purpose:** Processes an email tracking event received from a provider webhook.

**Step-by-step process:**

1. Look up `CampaignMessage` by `provider_message_id`. If not found, return `{"status": "error", "message": "Message not found"}`.
2. Get the associated recipient.
3. Determine what to update based on `event_type`:
   - `"opened"` → set `message.opened_at = now()`
   - `"clicked"` → set `message.clicked_at = now()`
   - `"replied"` → set `message.replied_at = now()`, set `recipient.current_status = "replied"`
   - `"bounced"` → set `message.bounced_at = now()`, set `recipient.current_status = "bounced"`
   - `"unsubscribed"` → set `recipient.current_status = "unsubscribed"`
4. Map `event_type` to a `CampaignEvent.event_type` value.
5. Create a `CampaignEvent` record with `event_payload_json = raw_data`.
6. Commit and return `{"status": "success"}`.

---

### 9.5 Reply Classifier Service — `services/reply_classifier_service.py`

**Function:** `classify_reply(db, recipient_id, campaign_id, reply_text) -> tuple(status, objection_type)`

**Purpose:** Analyzes a reply text to determine the investor's intent and detect objections.

**Step-by-step process:**

1. Convert `reply_text` to lowercase for keyword matching.
2. Detect `status`:
   - Contains "unsubscribe" or "remove me" → `"unsubscribed"`
   - Contains "out of office" or "on vacation" → `"out_of_office"`
   - Contains positive signals ("interested", "let's connect", "sounds good", "tell me more", "open to", "schedule") → `"positive_reply"`
   - Contains negative signals ("not interested", "pass on this", "not a fit", "no thank you") → `"negative_reply"`
   - Otherwise → `"needs_review"`
3. Detect `objection_type`:
   - Contains "ticket size", "minimum", "check size" → `"ticket_size"`
   - Contains "valuation", "price", "too expensive" → `"valuation"`
   - Contains "timing", "not the right time", "next year" → `"timing"`
   - Otherwise → `None`
4. Update `recipient.current_status` to the detected status.
5. If an `objection_type` was detected:
   - Create an `Objection` record with the `objection_text`, type, and a suggested response.
6. Commit and return `(status, objection_type)`.

---

### 9.6 Template Render Service — `services/template_render_service.py`

**Function:** `render_template(template_str, context) -> str`

**Purpose:** Renders a Jinja2 template string with context variables.

**Example:**

```python
template_str = "Hello {{ investor_name }}, we are reaching out about {{ company_name }}."
context = {"investor_name": "Jane Doe", "company_name": "Project Orion"}
result = render_template(template_str, context)
# → "Hello Jane Doe, we are reaching out about Project Orion."
```

This is used to personalize email subject lines and bodies before sending.

---

### 9.7 Reminder / Follow-up Service — `services/reminder_service.py`

**Function:** `run_followup_check(db, campaign_id) -> dict`

**Purpose:** Checks if any follow-up actions are due for recipients who haven't responded.

**Step-by-step process:**

1. Find all recipients where `current_status = "contacted"` (reached out but no reply).
2. For each such recipient, get all `CampaignSequenceStep` records for the campaign.
3. For each sequence step:
   - Check if `day_offset` days have passed since the recipient was contacted.
   - If yes and `condition = "no_reply"` and recipient still hasn't replied:
     - If step `channel = "linkedin"` or `action_type = "task"` → create a `DealTask` for the team member to perform manually.
     - If step `channel = "email"` → draft a follow-up message (future: send automatically).
4. Increment `tasks_created` counter.
5. Commit and return `{"status": "success", "tasks_created": N}`.

---

### 9.8 Analytics Service — `services/analytics_service.py`

**Function:** `get_campaign_metrics(db, campaign_id) -> dict`

**Purpose:** Computes and returns aggregated metrics for a campaign.

**Metrics returned:**

| Metric | Description |
|---|---|
| `total_recipients` | Total number of recipients |
| `recipient_status_breakdown` | Dict counting recipients by `current_status` |
| `emails_sent` | Count of messages with `status = "sent"` |
| `opened_count` | Count of messages with `opened_at` set |
| `clicked_count` | Count of messages with `clicked_at` set |
| `replied_count` | Count of messages with `replied_at` set |
| `bounced_count` | Count of messages with `bounced_at` set |
| `positive_reply_count` | Count of recipients with `current_status = "positive_reply"` |
| `open_rate` | `(opened_count / emails_sent) * 100` as percentage |
| `click_rate` | `(clicked_count / emails_sent) * 100` as percentage |
| `reply_rate` | `(replied_count / emails_sent) * 100` as percentage |
| `positive_reply_rate` | `(positive_reply_count / emails_sent) * 100` as percentage |
| `top_objections` | List of `{objection_type, count}` objects |
| `follow_ups_due_today` | Placeholder (currently always 0) |

---

### 9.9 CRM Sync Service — `services/crm_sync_service.py`

**Function:** `sync_to_crm(db, campaign_db_id, event_type, payload) -> dict`

**Purpose:** Sync campaign activity back to an external CRM via `connectors/crm_connector.py`.

**Activity types handled:** `campaign_created`, `email_sent`, `email_failed`, `reply_received`, `objection_logged`, `reminder_created`, `followup_drafted`.

**Process:**
1. Look up the campaign's `deal_id`
2. Call `crm_connector.sync_deal_activity(deal_id, event_type, payload)`
3. Create a `CampaignEvent` record reflecting the sync attempt

Currently `crm_connector.py` only logs the activity (placeholder) — it is not yet wired to a real CRM.

---

### 9.10 Campaign Creation Service — `services/campaign_creation_service.py`

**Function:** `create_campaign_from_shortlist(db, payload: CampaignCreateSchema) -> dict`

**Purpose:** Creates a campaign directly from a Matching Engine investor shortlist, generating personalized messages from templates (an alternative to the full `import_campaign` flow which expects pre-written messages).

**Step-by-step process:**
1. Check for a duplicate `campaign_id`
2. Read the global `auto_send` setting to decide whether generated messages need approval
3. Create the `Campaign` record
4. For each shortlisted investor, create a `CampaignRecipient`
5. Render the provided Jinja2 templates (initial outreach email, LinkedIn message) per recipient via `template_render_service`
6. Create `CampaignMessage` records from the rendered output
7. Create `CampaignSequenceStep` records from the payload's follow-up sequence
8. Sync `campaign_created` event to CRM

**Returns:** `{"status": ..., "campaign_id": ..., "recipient_count": ..., "message_count": ..., "auto_send_enabled": ...}`

---

### 9.11 WhatsApp Sender Service — `services/whatsapp_sender_service.py`

**Function:** `launch_whatsapp_campaign(db, campaign_id) -> dict`

**Purpose:** Sends approved WhatsApp messages to recipients via Twilio.

**Step-by-step process:**
1. Look up campaign; verify `status = "approved"`
2. Find recipients with a `contact_phone`
3. For each recipient, find their approved WhatsApp-channel `CampaignMessage`
4. Call `WhatsAppTwilioProvider.send_message(to_phone, body, metadata)`
5. Update message `status`, `sent_at`, `provider_message_id`
6. Create a `CampaignEvent`
7. Update `campaign.status = "running"`

**Returns:** `{"status": ..., "messages_sent": N, "messages_failed": N}`

---

## 10. Providers (Email Abstraction)

The provider layer abstracts email delivery. All providers implement the same interface so the service layer can switch between them without code changes.

---

### 10.1 Base Email Provider — `providers/base_email_provider.py`

Abstract base class defining the required interface:

```python
def send_email(to_email, subject, html_body, text_body=None, attachments=None, metadata=None) -> dict:
    # Must return:
    # {
    #   "provider": "provider_name",
    #   "provider_message_id": "unique_id_string",
    #   "status": "sent"  # or "failed"
    # }

def get_provider_name() -> str:
    # Must return a string like "sendgrid", "simulation", etc.
```

---

### 10.2 Simulation Provider — `providers/simulation_provider.py`

Used for local development and testing. Does not send any real email.

- Generates a unique `provider_message_id` in the format `sim_{uuid4}`
- Always returns `status = "sent"`
- Provider name: `"simulation"`

This allows the full send → webhook → analytics flow to be tested without a real email account.

---

### 10.3 SendGrid Provider — `providers/sendgrid_provider.py`

Fully implemented production email provider using the SendGrid Python SDK.

**Sends email via:**

1. Creates a `Mail` object with:
   - `from_email` from `settings.SENDGRID_FROM_EMAIL` / `settings.SENDGRID_FROM_NAME`
   - `to_email` from the recipient
   - `subject`
   - HTML content
   - Plain text content (if provided)
   - `custom_args` for tracking metadata
2. Calls `SendGridAPIClient(api_key).send(mail)`
3. Extracts `provider_message_id` from response header `X-Message-Id`
4. Returns success dict with status code and message ID

**Error handling:**
- Catches `HTTPError` from the SendGrid SDK and returns `status = "failed"` with error details
- Catches all other exceptions as generic failures

**Provider name:** `"sendgrid"`

---

### 10.4 Resend Provider — `providers/resend_provider.py`

Fully implemented production email provider using the Resend SDK.

**Sends email via:**
1. Sets `resend.api_key = settings.RESEND_API_KEY`
2. Builds payload with `from` (`settings.RESEND_FROM_NAME <settings.RESEND_FROM_EMAIL>`), `to`, `subject`, `html`, `text`
3. Calls `resend.Emails.send(payload)`
4. Extracts `provider_message_id` from the response `id`
5. Returns success/failure dict in the standard provider format

**Provider name:** `"resend"`

---

### 10.5 WhatsApp Twilio Provider — `providers/whatsapp_twilio_provider.py`

Implements `BaseWhatsAppProvider` for sending WhatsApp messages via Twilio.

**Credentials:** `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` (format `whatsapp:+<number>`)

**Sends message via:**
1. Initializes the Twilio `Client`
2. Normalizes the recipient phone number to `whatsapp:+<E.164 number>`
3. Calls `client.messages.create(from_=..., to=..., body=...)`
4. Returns `{"provider": "whatsapp_twilio", "provider_message_id": message.sid, "status": ...}`

**Status values from Twilio webhook:** `queued`, `sent`, `delivered`, `read`, `failed`, `undelivered` (received at `POST /webhooks/whatsapp/twilio`)

---

### 10.6 Stub Providers (Future)

These files exist as placeholders to be implemented later:

| File | Provider | Status |
|---|---|---|
| `gmail_provider.py` | Gmail API (OAuth2) | Stub only |
| `mailgun_provider.py` | Mailgun REST API | Stub only |
| `ses_provider.py` | AWS Simple Email Service | Stub only |
| `microsoft_graph_provider.py` | Microsoft Outlook / Graph API | Stub only |

---

## 10A. CRM Connector — `connectors/crm_connector.py`

**Function:** `sync_deal_activity(deal_id, activity_type, details) -> dict`

**Purpose:** Single integration point for pushing campaign activity back to an external CRM (HubSpot, Salesforce, or the ANTREP Deal Flow Engine).

**Current implementation:** Logs the activity and returns a success dict — no real outbound API call yet. This is the file to implement when wiring up a real CRM; `crm_sync_service.py` already calls it from all the relevant places (campaign created, email sent/failed, reply received, objection logged, follow-up drafted).

---

## 11. API Routes (Endpoints)

All routes are prefixed by their router. Interactive docs available at `http://localhost:8000/docs` when the server is running.

---

### 11.1 Campaign Routes — `routes/campaigns.py`

Base path: `/campaigns`

| Method | Path | Description |
|---|---|---|
| `POST` | `/campaigns` | Create a campaign from a Matching Engine shortlist (renders templates, generates messages) |
| `POST` | `/campaigns/import` | Import a fully-formed campaign JSON (recipients, messages, sequence steps included) |
| `GET` | `/campaigns` | List all campaigns |
| `GET` | `/campaigns/{campaign_id}` | Get a single campaign by ID |
| `POST` | `/campaigns/{campaign_id}/approve` | Approve a campaign (requires all required messages approved first) |
| `POST` | `/campaigns/{campaign_id}/launch` | Send initial outreach emails (uses configured `EMAIL_PROVIDER`) |
| `POST` | `/campaigns/{campaign_id}/launch-whatsapp` | Send approved WhatsApp messages via Twilio |
| `POST` | `/campaigns/{campaign_id}/run-followup-check` | Evaluate sequence steps; create draft follow-up messages and/or `DealTask`s |

**Import payload:** Full `CampaignInputSchema` JSON (see `sample_data/engagement_engine_input.json`)
**Create payload:** `CampaignCreateSchema` — campaign info + shortlist recipients + Jinja2 templates + sequence steps

---

### 11.2 Message Routes — `routes/messages.py`

Base path: `/messages`

| Method | Path | Description |
|---|---|---|
| `POST` | `/messages/{message_id}/approve` | Approve a single message (query param: `actor`) |
| `POST` | `/messages/{message_id}/reject` | Reject a single message (query param: `actor`) |

---

### 11.3 Webhook Routes — `routes/webhooks.py`

Base path: `/webhooks`

| Method | Path | Description |
|---|---|---|
| `POST` | `/webhooks/email/{provider}` | Receive an email tracking event (opens/clicks/replies/bounces/unsubscribes) |
| `POST` | `/webhooks/whatsapp/twilio` | Receive Twilio WhatsApp delivery status updates (queued/sent/delivered/read/failed) |

**Path param `{provider}`:** `simulation`, `sendgrid`, `resend`, etc.

**Payload (WebhookPayload schema):**
```json
{
  "event_type": "opened",
  "provider_message_id": "sim_abc123",
  "timestamp": "2026-05-26T10:00:00Z",
  "recipient_email": "jane@sequoia.com",
  "raw_data": {}
}
```

**Process:**
1. Saves raw payload as `ProviderWebhookEvent` with `processed = "pending"`
2. Calls `webhook_service.process_webhook_event()`
3. Updates `ProviderWebhookEvent.processed = "success"` or `"failed"`

---

### 11.4 Analytics Routes — `routes/analytics.py`

Base path: `/analytics`

| Method | Path | Description |
|---|---|---|
| `GET` | `/analytics/campaigns/{campaign_id}/metrics` | Get metrics for a campaign |

Returns the full metrics object from `analytics_service.get_campaign_metrics()` — counts, rates, top objections, recipient status breakdown, follow-ups due today.

---

### 11.5 Objection / Reply Routes — `routes/objections.py`

| Method | Path | Description |
|---|---|---|
| `POST` | `/campaigns/{campaign_id}/recipients/{recipient_id}/reply` | Log and classify a manual investor reply |
| `POST` | `/objections` | Create a structured objection record directly |
| `GET` | `/objections` | Query objections (filter by `investor_id`, `user_id`, `deal_id`, `campaign_id`) |
| `GET` | `/objections/suggest` | Get the suggested response template for a given `objection_type` |

**Reply payload:**
```json
{
  "reply_text": "We appreciate the outreach but the ticket size is too large for us."
}
```

**Reply response:**
```json
{
  "status": "negative_reply",
  "objection_type": "ticket_size"
}
```

---

### 11.6 Settings Routes — `routes/settings.py`

Base path: `/settings`

| Method | Path | Description |
|---|---|---|
| `GET` | `/settings` | List all system settings |
| `GET` | `/settings/{key}` | Get a single setting by key |
| `POST` | `/settings` | Create or update a setting |
| `PATCH` | `/settings/{key}` | Patch-update a setting's value |

**Key setting:** `auto_send` (`"true"`/`"false"`) — controls whether new messages and follow-up drafts require manual approval before sending. Seeded as `"false"` on app startup if not present.

---

## 12. Complete Workflow Walkthroughs

---

### Workflow 1: Campaign Import

```
External System / User
  └─► POST /campaigns/import
        (body: CampaignInputSchema JSON)
          └─► Pydantic validation
                └─► campaign_import_service.import_campaign()
                      ├─ Check duplicate campaign_id
                      ├─ Create Campaign (status=draft)
                      ├─ Create CampaignRecipients (status=not_contacted)
                      ├─ Create CampaignMessages (status=draft)
                      ├─ Create CampaignSequenceSteps
                      └─ AuditLog: campaign_imported
                            └─► Response: {campaign_id, recipient_count, message_count, status}
```

---

### Workflow 2: Message Approval

```
Human Reviewer
  └─► POST /messages/{message_id}/approve?actor=alice
        └─► approval_service.approve_message()
              ├─ Find message by message_id
              ├─ Set status=approved
              ├─ Set approved_by=alice, approved_at=now
              └─ AuditLog: message_approved
                    └─► Response: {status: success}

  (repeat for all messages requiring approval)

  └─► POST /campaigns/{campaign_id}/approve?actor=alice
        └─► approval_service.approve_campaign()
              ├─ Verify all required messages are approved
              ├─ Set campaign.status=approved
              └─ AuditLog: campaign_approved
                    └─► Response: {status: success}
```

---

### Workflow 3: Campaign Launch (Email Sending)

```
User / Scheduler
  └─► POST /campaigns/{campaign_id}/launch
        (body: {"mode": "simulation"})
          └─► email_sender_service.launch_campaign_simulation()
                ├─ Verify campaign.status=approved
                ├─ Select provider (SimulationProvider or SendGridProvider)
                ├─ Find recipients with current_status=not_contacted
                ├─ For each recipient:
                │    ├─ Find initial_outreach message
                │    ├─ provider.send_email(...)
                │    ├─ Update message: status=sent, sent_at, provider_message_id
                │    ├─ Update recipient: current_status=contacted
                │    └─ Create CampaignEvent: email_sent
                ├─ Update campaign.status=running
                └─ AuditLog: campaign_launched
                      └─► Response: {status: success, messages_sent: N}
```

---

### Workflow 4: Tracking Event (Webhook)

```
Email Provider (SendGrid / Simulation)
  └─► POST /webhooks/email/sendgrid
        (body: {event_type, provider_message_id, ...})
          ├─ Pydantic validation (WebhookPayload)
          ├─ Store ProviderWebhookEvent (processed=pending)
          └─► webhook_service.process_webhook_event()
                ├─ Find CampaignMessage by provider_message_id
                ├─ Update message timestamp (opened_at / clicked_at / replied_at / bounced_at)
                ├─ Update recipient.current_status if applicable
                ├─ Create CampaignEvent
                └─ ProviderWebhookEvent.processed=success
                      └─► Response: {status: success}
```

---

### Workflow 5: Reply Classification

```
Human or Webhook (reply received)
  └─► POST /campaigns/{id}/recipients/{id}/reply
        (body: {"reply_text": "Not the right time for us."})
          └─► reply_classifier_service.classify_reply()
                ├─ Keyword analysis on reply_text
                ├─ Determine status: negative_reply
                ├─ Detect objection_type: timing
                ├─ Update recipient.current_status=negative_reply
                └─ Create Objection record (status=pending)
                      └─► Response: {status: negative_reply, objection_type: timing}
```

---

### Workflow 6: Follow-up Check

```
Scheduler / Manual Trigger
  └─► POST /campaigns/{campaign_id}/run-followup-check
        └─► reminder_service.run_followup_check()
              ├─ Find recipients with current_status=contacted (no reply)
              ├─ For each recipient:
              │    ├─ Check CampaignSequenceSteps
              │    ├─ Evaluate day_offset conditions
              │    └─ If due and condition=no_reply:
              │         ├─ LinkedIn/task step → create DealTask
              │         └─ Email step → draft message (future)
              └─► Response: {status: success, tasks_created: N}
```

---

### Workflow 7: Analytics

```
User / Dashboard
  └─► GET /analytics/campaigns/{campaign_id}/metrics
        └─► analytics_service.get_campaign_metrics()
              ├─ Count recipients by status
              ├─ Count sent/opened/clicked/replied/bounced messages
              ├─ Calculate open/click/reply/positive-reply rates
              ├─ Aggregate objections by type
              └─► Response: full metrics object
```

---

## 13. Test Suite

**File:** `tests/` directory  
**Framework:** Pytest  
**HTTP Client:** TestClient from FastAPI (wraps HTTPX)

---

### Test Setup — `tests/conftest.py`

- Creates a separate `test.db` SQLite database so tests don't corrupt production data.
- Overrides the `get_db` FastAPI dependency to use the test session.
- Provides a `client` fixture (TestClient) available to all tests.
- All tables are created fresh per test session.

---

### test_campaign_import.py

**Tests:** `POST /campaigns/import`

Sends a sample campaign payload and asserts:
- Response contains `campaign_id`
- `recipient_count > 0`
- `message_count > 0`
- `status = "draft"`

---

### test_template_rendering.py

**Tests:** `template_render_service.render_template()`

Calls the function directly with a Jinja2 template and context dict. Asserts the output matches the expected rendered string.

---

### test_webhook_mapping.py

**Tests:** `POST /webhooks/email/simulation` with an unknown `provider_message_id`

Asserts that when a webhook arrives for a message ID that doesn't exist, the API returns HTTP 400 with message "Message not found".

---

### test_sending_simulation.py

**Tests the full approval and launch flow:**

1. Import campaign (via `POST /campaigns/import`)
2. Approve message (via `POST /messages/{id}/approve?actor=test_admin`)
3. Approve campaign (via `POST /campaigns/{id}/approve?actor=test_admin`)
4. Launch campaign (via `POST /campaigns/{id}/launch` with `{"mode": "simulation"}`)
5. Assert `messages_sent > 0`

---

### test_followup_rules.py

**Tests:** `POST /campaigns/{id}/run-followup-check`

After importing a campaign and setting recipient to `contacted` status, triggers follow-up check and asserts `tasks_created >= 0`.

---

## 14. Workers (Async Tasks)

**Directory:** `workers/`

These files are currently **commented out** and serve as stubs for future Celery integration.

| File | Task Name | Purpose |
|---|---|---|
| `celery_app.py` | — | Configures Celery with Redis broker |
| `send_email_worker.py` | `async_send_email` | Sends a single email asynchronously in background |
| `followup_worker.py` | `async_run_followup_check` | Runs follow-up rules for a campaign in background |
| `analytics_worker.py` | `async_generate_analytics_report` | Generates analytics report asynchronously |

### Why Celery?

Currently all operations are synchronous. For a production system with thousands of recipients, email sending must be done asynchronously so the API doesn't time out. Celery + Redis would allow:
- Queuing email sends across workers
- Scheduled follow-up jobs (e.g., "check every 6 hours")
- Retry logic for failed sends

**To enable:** Uncomment the worker files, set up Redis, and configure `CELERY_BROKER_URL` in `.env`.

---

## 15. Sample Data

**File:** `sample_data/engagement_engine_input.json`

A minimal valid campaign payload for testing the import flow.

### Contents:

- **Campaign:** `camp_test_011` — "Project Orion", AI Software sector, M&A Buy-Side
- **Recipient:** `rec_test_011` — Jane Doe at Sequoia Capital, contact: jane@sequoia.com, fit_score: 0.92
- **Message:** `msg_test_011` — Initial outreach email, requires_approval: true
- **Sequence Steps:**
  - Step 1: 3-day email follow-up (follow_up_1, condition: no_reply)
  - Step 2: 7-day LinkedIn task (condition: no_reply, requires_manual_approval: true)

### How to use:

```bash
curl -X POST http://localhost:8000/campaigns/import \
  -H "Content-Type: application/json" \
  -d @sample_data/engagement_engine_input.json
```

---

## 16. Error Handling Strategy

### Service Layer

All services return a dictionary:
```json
{"status": "success", "data": {...}}
// or
{"status": "error", "message": "Human-readable error message"}
```

### Route Layer

Routes convert service errors into HTTP exceptions:
- `404 Not Found` — Resource doesn't exist
- `400 Bad Request` — Business rule violation (e.g., messages not approved, duplicate campaign)
- `422 Unprocessable Entity` — Pydantic validation failure (automatic, from FastAPI)

### Database Layer

- `IntegrityError` (duplicate unique field) is caught in `import_campaign` with rollback.
- All sessions are properly closed in `finally` blocks via `get_db()`.

### Provider Layer

- `SendGridProvider` catches `HTTPError` and generic `Exception`, returning `status = "failed"` with details instead of raising.
- `SimulationProvider` never fails (always returns `status = "sent"`).

---

## 17. Running the Project

### Prerequisites

- Python 3.9+
- Virtual environment set up at `engage/`

### Installation

```bash
cd engagement_engine

# Activate virtual environment (Windows)
engage\Scripts\activate

# Activate virtual environment (Mac/Linux)
source engage/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Edit `.env` to set your email provider and API keys:

```env
EMAIL_PROVIDER=simulation       # Use simulation for testing
SENDGRID_API_KEY=SG.xxx...      # Required only for EMAIL_PROVIDER=sendgrid
```

### Start the Server

```bash
uvicorn main:app --reload
```

Server runs at: `http://localhost:8000`  
Interactive API docs: `http://localhost:8000/docs`  
ReDoc documentation: `http://localhost:8000/redoc`

### Run the Tests

```bash
pytest
pytest -v          # Verbose output
pytest tests/test_campaign_import.py   # Single test file
```

### Quick End-to-End Test

```bash
# 1. Import the sample campaign
curl -X POST http://localhost:8000/campaigns/import \
  -H "Content-Type: application/json" \
  -d @sample_data/engagement_engine_input.json

# 2. Approve the message (replace msg_test_011 with your message_id)
curl -X POST "http://localhost:8000/messages/msg_test_011/approve?actor=admin"

# 3. Approve the campaign
curl -X POST "http://localhost:8000/campaigns/camp_test_011/approve?actor=admin"

# 4. Launch the campaign
curl -X POST http://localhost:8000/campaigns/camp_test_011/launch \
  -H "Content-Type: application/json" \
  -d '{"mode": "simulation"}'

# 5. Simulate a webhook event (email opened)
curl -X POST http://localhost:8000/webhooks/email/simulation \
  -H "Content-Type: application/json" \
  -d '{"event_type": "opened", "provider_message_id": "sim_xxxx"}'

# 6. Check analytics
curl http://localhost:8000/analytics/campaigns/camp_test_011/metrics
```

---

## 18. Future Enhancements

| Enhancement | Description | Priority |
|---|---|---|
| Celery + Redis | Async email sending via task queue | High |
| Gmail Provider | OAuth2-based Gmail sending | Medium |
| Mailgun Provider | Mailgun REST API integration | Medium |
| AWS SES Provider | Amazon SES email delivery | Medium |
| Microsoft Graph | Outlook/Office365 sending | Medium |
| CRM Sync | Real ANTREP Deal Flow Engine API integration | High |
| A/B Testing | Support message variants per recipient | Medium |
| ML Reply Classification | ML-based sentiment analysis (beyond keyword matching) | Low |
| Suppression Management | Auto-add bounces/unsubscribes to SuppressionList | High |
| Reporting Dashboard | UI for campaign analytics | Low |
| Authentication & RBAC | JWT auth with role-based permissions | High |
| Rate Limiting | Throttle outbound emails per day/hour | High |
| Bulk Import | Support importing multiple campaigns at once | Low |
| Template Library | Reusable template storage and selection | Low |

---

## 19. Quick Reference — All File Paths

```
engagement_engine/
│
├── main.py                                  Entry point, FastAPI app, CORS, routers
├── config.py                                App settings, environment variable loading
├── database.py                              SQLAlchemy engine, session, Base, get_db()
├── requirements.txt                         Python dependencies
├── .env                                     API keys, DB URL, provider settings
├── README.md                                User-facing quick start guide
├── engagement.db                            Primary SQLite database
├── test.db                                  Test SQLite database
│
├── models/
│   ├── __init__.py                          Exports all models
│   ├── campaign.py                          Campaign table → campaigns
│   ├── recipient.py                         CampaignRecipient table → campaign_recipients
│   ├── message.py                           CampaignMessage table → campaign_messages
│   ├── event.py                             CampaignEvent, ProviderWebhookEvent, SuppressionList
│   ├── sequence.py                          CampaignSequenceStep table → campaign_sequence_steps
│   ├── objection.py                         Objection table → objections
│   ├── task.py                              DealTask table → deal_tasks
│   └── audit_log.py                         AuditLog table → audit_logs
│
├── schemas/
│   ├── __init__.py
│   ├── campaign_input_schema.py             Pydantic: CampaignInputSchema (import payload)
│   └── webhook_schema.py                    Pydantic: WebhookPayload
│
├── services/
│   ├── __init__.py                          Exports all services
│   ├── campaign_import_service.py           import_campaign()
│   ├── approval_service.py                  approve/reject message + campaign
│   ├── email_sender_service.py              launch_campaign_simulation()
│   ├── webhook_service.py                   process_webhook_event()
│   ├── reply_classifier_service.py          classify_reply()
│   ├── template_render_service.py           render_template()
│   ├── reminder_service.py                  run_followup_check()
│   ├── analytics_service.py                 get_campaign_metrics()
│   └── crm_sync_service.py                  sync_to_crm() (placeholder)
│
├── providers/
│   ├── __init__.py                          Exports all providers
│   ├── base_email_provider.py               Abstract base class
│   ├── simulation_provider.py               Simulation (test) provider — always succeeds
│   ├── sendgrid_provider.py                 SendGrid API — production ready
│   ├── gmail_provider.py                    Gmail stub — not implemented
│   ├── mailgun_provider.py                  Mailgun stub — not implemented
│   ├── ses_provider.py                      AWS SES stub — not implemented
│   └── microsoft_graph_provider.py          Microsoft 365 stub — not implemented
│
├── routes/
│   ├── __init__.py
│   ├── campaigns.py                         /campaigns endpoints
│   ├── messages.py                          /messages endpoints
│   ├── webhooks.py                          /webhooks endpoints
│   ├── analytics.py                         /analytics endpoints
│   └── objections.py                        /campaigns/{id}/recipients/{id}/reply
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                          Test DB, fixtures, TestClient
│   ├── test_campaign_import.py              Tests /campaigns/import
│   ├── test_template_rendering.py           Tests render_template()
│   ├── test_webhook_mapping.py              Tests /webhooks/email/{provider}
│   ├── test_sending_simulation.py           Tests full approve + launch flow
│   └── test_followup_rules.py              Tests /run-followup-check
│
├── workers/
│   ├── __init__.py
│   ├── celery_app.py                        Celery setup (commented out)
│   ├── send_email_worker.py                 async_send_email task (commented out)
│   ├── followup_worker.py                   async_run_followup_check task (commented out)
│   └── analytics_worker.py                  async_generate_analytics_report task (commented out)
│
└── sample_data/
    └── engagement_engine_input.json         Sample campaign import payload
```

---

*Documentation generated: 2026-05-26 | ANTREP AI Engagement Engine v1.0.0*
