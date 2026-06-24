"""Populate the local database with realistic sample data for manual testing.

Run with: python -m scripts.seed_data
Safe to re-run — clears existing rows in dependency order first.
"""

from datetime import date, datetime, timedelta, timezone

from app.core.database import SessionLocal
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.models.customer import Customer
from app.models.message import Message, MessageTemplate
from app.models.photo import Photo
from app.models.user import User


def clear_existing(db) -> None:
    for model in (AuditLog, Message, Photo, Appointment, Customer, MessageTemplate, User):
        db.query(model).delete()
    db.commit()


def seed(db) -> None:
    admin = User(role="admin", name="Dana Admin", email="dana.admin@clinic.test", phone="555-0100")
    stylist_1 = User(role="stylist", name="Marco Reyes", email="marco.reyes@clinic.test", phone="555-0101")
    stylist_2 = User(role="stylist", name="Priya Shah", email="priya.shah@clinic.test", phone="555-0102")
    front_desk = User(role="front_desk", name="Jamie Lee", email="jamie.lee@clinic.test", phone="555-0103")
    customer_user = User(
        role="customer", name="Alex Customer", email="alex.customer@clinic.test", phone="555-0200"
    )
    db.add_all([admin, stylist_1, stylist_2, front_desk, customer_user])
    db.flush()

    customers = [
        Customer(
            user_id=customer_user.id,
            name="Alex Customer",
            phone="555-0200",
            email="alex.customer@clinic.test",
            address="100 Maple St, Springfield",
            date_of_birth=date(1985, 4, 12),
            referral_source="Google Search",
            consultation_date=date.today() - timedelta(days=30),
            hair_loss_stage="Norwood III",
            treatment_interest="Hair Restoration Session",
            status="active_customer",
            assigned_stylist_id=stylist_1.id,
            notes="Prefers morning appointments.",
            created_by=front_desk.id,
        ),
        Customer(
            name="Jordan Park",
            phone="555-0201",
            email="jordan.park@example.test",
            address="22 Birch Ave, Springfield",
            referral_source="Instagram Ad",
            status="lead",
            notes="Inquired about wig consultation, not yet scheduled.",
            created_by=front_desk.id,
        ),
        Customer(
            name="Morgan Diaz",
            phone="555-0202",
            email="morgan.diaz@example.test",
            consultation_date=date.today() + timedelta(days=3),
            hair_loss_stage="Norwood II",
            treatment_interest="Conservative Simulation",
            status="consultation_scheduled",
            assigned_stylist_id=stylist_2.id,
            created_by=front_desk.id,
        ),
        Customer(
            name="Taylor Brooks",
            phone="555-0203",
            email="taylor.brooks@example.test",
            consultation_date=date.today() - timedelta(days=400),
            hair_loss_stage="Norwood V",
            treatment_interest="Maintenance Visit",
            status="maintenance_customer",
            assigned_stylist_id=stylist_1.id,
            notes="Maintenance visit every 6 weeks.",
            created_by=front_desk.id,
        ),
        Customer(
            name="Riley Chen",
            phone="555-0204",
            email="riley.chen@example.test",
            consultation_date=date.today() - timedelta(days=200),
            status="inactive_customer",
            notes="No response to last 3 outreach attempts.",
            created_by=front_desk.id,
        ),
    ]
    db.add_all(customers)
    db.flush()

    alex, jordan, morgan, taylor, riley = customers

    appointments = [
        Appointment(
            customer_id=alex.id,
            stylist_id=stylist_1.id,
            type="hair_restoration_session",
            status="confirmed",
            scheduled_at=datetime.now(timezone.utc) + timedelta(days=2, hours=10),
            duration_minutes=90,
            created_by=front_desk.id,
        ),
        Appointment(
            customer_id=morgan.id,
            stylist_id=stylist_2.id,
            type="consultation",
            status="scheduled",
            scheduled_at=datetime.now(timezone.utc) + timedelta(days=3, hours=14),
            duration_minutes=45,
            created_by=front_desk.id,
        ),
        Appointment(
            customer_id=taylor.id,
            stylist_id=stylist_1.id,
            type="maintenance_visit",
            status="scheduled",
            scheduled_at=datetime.now(timezone.utc) + timedelta(days=10, hours=9),
            duration_minutes=30,
            created_by=front_desk.id,
        ),
        Appointment(
            customer_id=alex.id,
            stylist_id=stylist_1.id,
            type="consultation",
            status="completed",
            scheduled_at=datetime.now(timezone.utc) - timedelta(days=30, hours=-11),
            duration_minutes=45,
            created_by=front_desk.id,
        ),
        Appointment(
            customer_id=riley.id,
            stylist_id=stylist_2.id,
            type="follow_up",
            status="no_show",
            scheduled_at=datetime.now(timezone.utc) - timedelta(days=14, hours=-13),
            duration_minutes=30,
            created_by=front_desk.id,
        ),
    ]
    db.add_all(appointments)

    photos = [
        Photo(
            customer_id=alex.id,
            category="before",
            subtype="front",
            storage_key=f"customers/{alex.id}/before/front.jpg",
            uploaded_by=front_desk.id,
            notes="Initial consultation photo set.",
        ),
        Photo(
            customer_id=alex.id,
            category="before",
            subtype="crown",
            storage_key=f"customers/{alex.id}/before/crown.jpg",
            uploaded_by=front_desk.id,
        ),
        Photo(
            customer_id=alex.id,
            category="simulation",
            subtype="moderate",
            storage_key=f"customers/{alex.id}/simulation/moderate.jpg",
            uploaded_by=stylist_1.id,
            notes="Manually edited simulation, moderate density.",
        ),
        Photo(
            customer_id=alex.id,
            category="result",
            subtype="month_1",
            storage_key=f"customers/{alex.id}/result/month_1.jpg",
            uploaded_by=stylist_1.id,
        ),
    ]
    db.add_all(photos)

    templates = [
        MessageTemplate(
            name="Appointment Reminder (SMS)",
            channel="sms",
            body="Hi {{customer_name}}, reminder: your {{appointment_type}} is on {{appointment_date}}.",
            variables={"customer_name": "string", "appointment_type": "string", "appointment_date": "string"},
            created_by=admin.id,
        ),
        MessageTemplate(
            name="Consultation Confirmation (Email)",
            channel="email",
            subject="Your consultation is confirmed",
            body="Hi {{customer_name}}, your consultation on {{consultation_date}} is confirmed.",
            variables={"customer_name": "string", "consultation_date": "string"},
            created_by=admin.id,
        ),
        MessageTemplate(
            name="Maintenance Due Reminder (SMS)",
            channel="sms",
            body="Hi {{customer_name}}, you're due for a maintenance visit. Reply to schedule.",
            variables={"customer_name": "string"},
            created_by=admin.id,
        ),
    ]
    db.add_all(templates)
    db.flush()

    messages = [
        Message(
            customer_id=alex.id,
            channel="sms",
            template_id=templates[0].id,
            direction="outbound",
            status="delivered",
            content="Hi Alex, reminder: your hair_restoration_session is on the upcoming date.",
            sent_by=None,
        ),
        Message(
            customer_id=morgan.id,
            channel="email",
            template_id=templates[1].id,
            direction="outbound",
            status="sent",
            content="Hi Morgan, your consultation is confirmed.",
            sent_by=front_desk.id,
        ),
    ]
    db.add_all(messages)
    db.commit()

    print(f"Users:        {db.query(User).count()}")
    print(f"Customers:    {db.query(Customer).count()}")
    print(f"Appointments: {db.query(Appointment).count()}")
    print(f"Photos:       {db.query(Photo).count()}")
    print(f"Templates:    {db.query(MessageTemplate).count()}")
    print(f"Messages:     {db.query(Message).count()}")


def main() -> None:
    db = SessionLocal()
    try:
        clear_existing(db)
        seed(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
