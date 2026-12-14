from datetime import time
from decimal import Decimal

from sqlalchemy import select

from core.config import settings
from core.security import hash_password
from db.database import SessionLocal
from models.address import Country, State
from models.departments import Department
from models.doctors import Availability, Doctor
from models.roles import Role
from models.services import Categories, Services
from models.users import User
from models.wards import Wards


def seed_roles(db):
    roles = ["admin", "receptionist"]

    for role_name in roles:
        existing = db.scalar(
            select(Role).where(Role.name == role_name)
        )

        if existing is None:
            db.add(Role(name=role_name))

    db.flush()


def seed_admin(db):
    admin_role = db.scalar(
        select(Role).where(Role.name == "admin")
    )

    existing = db.scalar(
        select(User).where(
            User.email == settings.initial_admin_email
        )
    )

    if existing is None:
        admin = User(
            first_name="System",
            last_name="Admin",
            email=settings.initial_admin_email,
            password=hash_password(
                settings.initial_admin_password.get_secret_value()
            ),
            role_id=admin_role.id,
            is_active=True
        )

        db.add(admin)


def seed_wards(db):
    wards = [
        {
            "ward_name": "General Ward",
            "ward_type": "general",
            "daily_charge": 500,
            "total_beds": 20,
            "available_beds": 20,
        },
        {
            "ward_name": "ICU",
            "ward_type": "icu",
            "daily_charge": 3000,
            "total_beds": 10,
            "available_beds": 10,
        },
        {
            "ward_name": "Private Ward",
            "ward_type": "private",
            "daily_charge": 1500,
            "total_beds": 5,
            "available_beds": 5,
        },
    ]

    for ward_data in wards:
        existing = db.scalar(
            select(Wards).where(
                Wards.ward_name == ward_data["ward_name"]
            )
        )

        if existing is None:
            db.add(Wards(**ward_data))

def seed_service_categories(db):

    categories = [
        (
            "Consultation",
            "Doctor consultations and follow-up visits"
        ),
        (
            "Laboratory",
            "Blood tests, urine tests and other pathology services"
        ),
        (
            "Radiology",
            "X-ray, ultrasound, CT scan and MRI"
        ),
        (
            "Procedures",
            "Minor procedures and dressings"
        ),
        (
            "Room & Bed",
            "General ward, private room and ICU charges"
        ),
        (
            "Pharmacy",
            "Medicines and medical supplies"
        ),
        (
            "Emergency",
            "Emergency and ambulance services"
        ),
    ]

    for name, description in categories:

        existing = db.scalar(
            select(Categories).where(
                Categories.name == name
            )
        )

        if existing is None:
            db.add(
                Categories(
                    name=name,
                    description=description
                )
            )
            print(f"Created category: {name}")

    db.flush()

def seed_services(db):

    services = [
        # Laboratory Tests - Category 2
        ("Complete Blood Count (CBC)", 2, "350.00"),
        ("Blood Sugar (Fasting)", 2, "100.00"),
        ("Lipid Profile", 2, "700.00"),
        ("Urine Routine", 2, "150.00"),

        # Radiology - Category 3
        ("Chest X-Ray", 3, "400.00"),
        ("Ultrasound Abdomen", 3, "1200.00"),
        ("CT Scan Head", 3, "3500.00"),
        ("MRI Brain", 3, "6500.00"),

        # Procedures - Category 4
        ("Wound Dressing", 4, "250.00"),
        ("Suturing (Minor)", 4, "800.00"),
        ("Nebulization", 4, "200.00"),
    ]

    for service_name, category_id, price in services:

        existing = db.scalar(
            select(Services).where(
                Services.service_name == service_name
            )
        )

        if existing is None:
            db.add(
                Services(
                    service_name=service_name,
                    category_id=category_id,
                    price=Decimal(price),
                    is_active=True
                )
            )

            print(f"Created service: {service_name}")

    db.flush()

def seed_countries(db):

    existing = db.scalar(
        select(Country).where(
            Country.code == "IN"
        )
    )

    if existing is None:
        db.add(
            Country(
                name="India",
                code="IN"
            )
        )

    db.flush()

def seed_states(db):

    country = db.scalar(
        select(Country).where(Country.code == "IN")
    )

    if country is None:
        raise ValueError("India country not found")

    states = [
        # Union Territories
        ("Andaman and Nicobar Islands", "AN"),
        ("Chandigarh", "CH"),
        ("Dadra and Nagar Haveli and Daman and Diu", "DH"),
        ("Delhi", "DL"),
        ("Jammu and Kashmir", "JK"),
        ("Ladakh", "LA"),
        ("Lakshadweep", "LD"),
        ("Puducherry", "PY"),

        # States
        ("Andhra Pradesh", "AP"),
        ("Arunachal Pradesh", "AR"),
        ("Assam", "AS"),
        ("Bihar", "BR"),
        ("Chhattisgarh", "CG"),
        ("Goa", "GA"),
        ("Gujarat", "GJ"),
        ("Haryana", "HR"),
        ("Himachal Pradesh", "HP"),
        ("Jharkhand", "JH"),
        ("Karnataka", "KA"),
        ("Kerala", "KL"),
        ("Madhya Pradesh", "MP"),
        ("Maharashtra", "MH"),
        ("Manipur", "MN"),
        ("Meghalaya", "ML"),
        ("Mizoram", "MZ"),
        ("Nagaland", "NL"),
        ("Odisha", "OD"),
        ("Punjab", "PB"),
        ("Rajasthan", "RJ"),
        ("Sikkim", "SK"),
        ("Tamil Nadu", "TN"),
        ("Telangana", "TS"),
        ("Tripura", "TR"),
        ("Uttar Pradesh", "UP"),
        ("Uttarakhand", "UK"),
        ("West Bengal", "WB"),
    ]

    for name, code in states:

        existing = db.scalar(
            select(State).where(
                State.country_id == country.id,
                State.code == code
            )
        )

        if existing is None:
            db.add(
                State(
                    country_id=country.id,
                    name=name,
                    code=code
                )
            )
            print(f"Created state: {name}")

    db.flush()
def seed_departments(db):

    departments = [
        ("Cardiology", "Heart and cardiovascular care"),
        ("Neurology", "Brain and nervous system care"),
        ("Orthopedics", "Bones and joints care"),
    ]

    for name, description in departments:

        existing = db.scalar(
            select(Department).where(
                Department.name == name
            )
        )

        if existing is None:
            db.add(
                Department(
                    name=name,
                    description=description,
                )
            )

    db.flush()

def seed_doctors(db):

    doctors = [
        {
            "first_name": "Vikram",
            "last_name": "Sharma",
            "email": "vikram.sharma@example.com",
            "phone": "9876543210",
            "specialization": "Cardiologist",
            "department_id": 1,
            "experience": 12,
            "fees": 1200,
            "availbilty": [
                {"day": "Monday", "start_time": "09:00:00", "end_time": "13:00:00"},
                {"day": "Wednesday", "start_time": "09:00:00", "end_time": "13:00:00"},
                {"day": "Friday", "start_time": "10:00:00", "end_time": "14:00:00"},
            ],
        },
        {
            "first_name": "Priya",
            "last_name": "Verma",
            "email": "priya.verma@example.com",
            "phone": "9876543211",
            "specialization": "Neurologist",
            "department_id": 2,
            "experience": 9,
            "fees": 1500,
            "availbilty": [
                {"day": "Tuesday", "start_time": "10:00:00", "end_time": "14:00:00"},
                {"day": "Thursday", "start_time": "10:00:00", "end_time": "14:00:00"},
                {"day": "Saturday", "start_time": "09:00:00", "end_time": "12:00:00"},
            ],
        },
        {
            "first_name": "Rahul",
            "last_name": "Mehta",
            "email": "rahul.mehta@example.com",
            "phone": "9876543212",
            "specialization": "Orthopedic Surgeon",
            "department_id": 3,
            "experience": 7,
            "fees": 1000,
            "availbilty": [
                {"day": "Monday", "start_time": "14:00:00", "end_time": "18:00:00"},
                {"day": "Wednesday", "start_time": "14:00:00", "end_time": "18:00:00"},
                {"day": "Saturday", "start_time": "10:00:00", "end_time": "14:00:00"},
            ],
        },
    ]

    for data in doctors:

        # 1. Validate department ID
        department = db.get(Department, data["department_id"])

        if department is None:
            raise ValueError(
                f"Department ID {data['department_id']} does not exist"
            )

        # 2. Check existing doctor by email
        doctor = db.scalar(
            select(Doctor).where(
                Doctor.email == data["email"]
            )
        )

        # 3. Create doctor only if not exists
        if doctor is None:
            doctor = Doctor(
                first_name=data["first_name"],
                last_name=data["last_name"],
                email=data["email"],
                phone=data["phone"],
                specialization=data["specialization"],
                department_id=data["department_id"],
                experience=data["experience"],
                fees=Decimal(str(data["fees"])),
                is_active=True,
            )

            db.add(doctor)
            db.flush()

            print(f"Created doctor: {doctor.first_name} {doctor.last_name}")
        else:
            print(f"Doctor already exists: {doctor.email}")

        # 4. Seed doctor availability
        for slot in data["availbilty"]:

            start_time = time.fromisoformat(slot["start_time"])
            end_time = time.fromisoformat(slot["end_time"])

            existing_slot = db.scalar(
                select(Availability).where(
                    Availability.doctor_id == doctor.id,
                    Availability.day == slot["day"],
                    Availability.start_time == start_time,
                    Availability.end_time == end_time,
                )
            )

            if existing_slot is None:
                db.add(
                    Availability(
                        doctor_id=doctor.id,
                        day=slot["day"],
                        start_time=start_time,
                        end_time=end_time,
                    )
                )

                print(
                    f"Added availability: {doctor.first_name} - {slot['day']}"
                )

    db.flush()

def seed_database():
    with SessionLocal() as db:
        try:
            seed_roles(db)
            seed_admin(db)
            seed_wards(db)

            seed_service_categories(db)
            seed_services(db)
            seed_countries(db)
            seed_states(db)
            seed_departments(db)
            seed_doctors(db)


            db.commit()
            print("Database seeding completed")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_database()