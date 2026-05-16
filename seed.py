"""
Seed script — populates the Consultants DB with demo users, form templates,
and assignments so you can test each role immediately.

Credentials printed at the end.
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import bcrypt
from datetime import datetime

# ── DB setup ──────────────────────────────────────────────────────────────────
DATABASE_URL = "postgresql://postgres:factory123@localhost:5432/Consultants"
engine  = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
db      = Session()

from models import Base, User, RoleEnum, FormTemplate, Assignment, AssignmentStatus

# Fresh tables
Base.metadata.create_all(bind=engine)

def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

# ── Helper: skip if username already exists ───────────────────────────────────
def get_or_create_user(username, email, password, role):
    u = db.query(User).filter(User.username == username).first()
    if u:
        print(f"  > user '{username}' already exists, skipping")
        return u
    u = User(username=username, email=email, hashed_password=hash_pw(password), role=role)
    db.add(u); db.flush()
    return u

print("\n--------------------------------------------------")
print("  ConsultantOS -- Database Seeding Script")
print("--------------------------------------------------")

# ── 1. ADMINS (1) ─────────────────────────────────────────────────────────────
print("\n[1/4] Creating admin account...")
admin = get_or_create_user("superadmin",   "admin@consultantos.com",      "Admin@1234",  RoleEnum.admin)

# ── 2. CONSULTANTS (2) ────────────────────────────────────────────────────────
print("[2/4] Creating consultant accounts...")
cons1 = get_or_create_user("jane_consultant", "jane@firm.com",            "Consult@1234", RoleEnum.consultant)
cons2 = get_or_create_user("john_advisor",    "john@firm.com",            "Advise@1234",  RoleEnum.consultant)

# ── 3. CLIENTS (5) ────────────────────────────────────────────────────────────
print("[3/4] Creating client accounts...")
cli1 = get_or_create_user("alice_client",  "alice@mail.com",  "Client@1234", RoleEnum.client)
cli2 = get_or_create_user("bob_client",    "bob@mail.com",    "Client@1234", RoleEnum.client)
cli3 = get_or_create_user("charlie_client","charlie@mail.com","Client@1234", RoleEnum.client)
cli4 = get_or_create_user("diana_client",  "diana@mail.com",  "Client@1234", RoleEnum.client)
cli5 = get_or_create_user("eve_client",    "eve@mail.com",    "Client@1234", RoleEnum.client)

db.flush()

# ── 4. FORM TEMPLATES (3) ────────────────────────────────────────────────────
print("[4/4] Creating form templates + assignments...")

TEMPLATES = [
    {
        "title": "Initial Client Consultation",
        "description": "Gathers preliminary goals and background from a new client.",
        "schema_data": {
            "fields": [
                {"id": "full_name",   "type": "text",     "label": "Full Name",              "required": True},
                {"id": "dob",         "type": "text",     "label": "Date of Birth",           "required": True},
                {"id": "goals",       "type": "textarea", "label": "What are your main goals?","required": True},
                {"id": "prev_exp",    "type": "textarea", "label": "Any previous consultancy experience?", "required": False},
                {"id": "agree_terms", "type": "checkbox", "label": "I agree to the terms",   "required": True},
            ]
        },
        "user": cons1,
    },
    {
        "title": "Financial Risk Profile",
        "description": "Evaluates client's financial risk tolerance and investment horizon.",
        "schema_data": {
            "fields": [
                {"id": "annual_income",   "type": "text",     "label": "Annual Income (USD)", "required": True},
                {"id": "savings",         "type": "text",     "label": "Total Savings",       "required": True},
                {"id": "risk_tolerance",  "type": "text",     "label": "Risk Tolerance (1-10)","required": True},
                {"id": "investment_goal", "type": "textarea", "label": "Investment Goals",    "required": True},
            ]
        },
        "user": cons1,
    },
    {
        "title": "Exit Strategy Feedback",
        "description": "Collects feedback on a client's exit planning from a business.",
        "schema_data": {
            "fields": [
                {"id": "business_name",   "type": "text",     "label": "Business Name",       "required": True},
                {"id": "exit_timeline",   "type": "text",     "label": "Planned Exit Date",   "required": True},
                {"id": "exit_reason",     "type": "textarea", "label": "Reason for exiting",  "required": True},
                {"id": "satisfied",       "type": "checkbox", "label": "Satisfied with the guidance?","required": False},
            ]
        },
        "user": cons2,
    },
]

templates = []
for t in TEMPLATES:
    existing = db.query(FormTemplate).filter(FormTemplate.title == t["title"]).first()
    if existing:
        print(f"  > template '{t['title']}' already exists, skipping")
        templates.append(existing)
        continue
    tmpl = FormTemplate(
        title=t["title"],
        description=t["description"],
        schema_data=t["schema_data"],
        is_global=False,
        created_by=t["user"].id,
    )
    db.add(tmpl); db.flush()
    templates.append(tmpl)

# ── 5. ASSIGNMENTS ─────────────────────────────────────────────────────────────
ASSIGN = [
    # (consultant, client, template_idx, status)
    (cons1, cli1, 0, AssignmentStatus.in_progress),
    (cons1, cli2, 1, AssignmentStatus.not_started),
    (cons1, cli3, 0, AssignmentStatus.submitted),
    (cons2, cli4, 2, AssignmentStatus.not_started),
    (cons2, cli5, 2, AssignmentStatus.reviewed),
]

for consultant, client, tmpl_idx, status in ASSIGN:
    existing = db.query(Assignment).filter(
        Assignment.consultant_id == consultant.id,
        Assignment.client_id    == client.id,
        Assignment.template_id  == templates[tmpl_idx].id,
    ).first()
    if existing:
        print(f"  > assignment {consultant.username} -> {client.username} already exists, skipping")
        continue
    a = Assignment(
        consultant_id=consultant.id,
        client_id=client.id,
        template_id=templates[tmpl_idx].id,
        status=status,
        started_at=datetime.utcnow() if status != AssignmentStatus.not_started else None,
        submitted_at=datetime.utcnow() if status in [AssignmentStatus.submitted, AssignmentStatus.reviewed] else None,
    )
    db.add(a)

db.commit()
db.close()

print("\n  Seeding complete!\n")
print("==================================================")
print("   DEMO CREDENTIALS")
print("==================================================")
print("\n[ADMIN]")
print("   Username : superadmin")
print("   Password : Admin@1234")
print("   Email    : admin@consultantos.com")

print("\n[CONSULTANTS]")
print("   Username : jane_consultant   Password : Consult@1234")
print("   Username : john_advisor      Password : Advise@1234")

print("\n[CLIENTS]  (all share password: Client@1234)")
for user in ["alice_client", "bob_client", "charlie_client", "diana_client", "eve_client"]:
    print(f"   Username : {user}")

print("\n==================================================\n")
