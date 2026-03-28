from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.models.department import Department
from app.models.doctor_profile import DoctorProfile
from app.models.hospital import Hospital
from app.models.user import User, UserRole


class BootstrapService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def seed_defaults(self, db: Session) -> None:
        hospital = db.query(Hospital).filter(Hospital.slug == "citycare-general").first()
        if not hospital:
            hospital = Hospital(
                name=self.settings.default_hospital_name,
                slug="citycare-general",
                address="221 Wellness Avenue, Bengaluru",
                timezone="Asia/Kolkata",
                contact_phone="+91 90000 00000",
            )
            db.add(hospital)
            db.flush()
        else:
            if hospital.name in {None, "", "CityCare General Hospital"}:
                hospital.name = self.settings.default_hospital_name
            if not hospital.address:
                hospital.address = "221 Wellness Avenue, Bengaluru"
            if not hospital.timezone:
                hospital.timezone = "Asia/Kolkata"
            if not hospital.contact_phone:
                hospital.contact_phone = "+91 90000 00000"

        department_data = [
            ("General Medicine", "GEN", 12),
            ("Cardiology", "CARD", 18),
            ("Orthopedics", "ORTH", 20),
            ("Pediatrics", "PEDS", 15),
        ]
        existing_departments = {dept.name for dept in db.query(Department).filter(Department.hospital_id == hospital.id).all()}
        for name, code, avg in department_data:
            if name not in existing_departments:
                db.add(
                    Department(
                        hospital_id=hospital.id,
                        name=name,
                        code=code,
                        average_consultation_minutes=avg,
                    )
                )
        db.flush()

        self._ensure_demo_admin(db, hospital.id)
        if self.settings.enable_demo_seed:
            self._seed_demo_doctors(db, hospital.id)
        db.commit()

    def _ensure_demo_admin(self, db: Session, hospital_id) -> None:
        admin_email = self.settings.default_admin_email.lower()
        admin = db.query(User).filter(User.email == admin_email).first()
        if not admin:
            admin = User(
                full_name="Platform Admin",
                email=admin_email,
                password_hash=get_password_hash(self.settings.default_admin_password),
                role=UserRole.ADMIN,
                primary_hospital_id=hospital_id,
            )
            db.add(admin)
            db.flush()
            return

        admin.full_name = admin.full_name or "Platform Admin"
        admin.password_hash = get_password_hash(self.settings.default_admin_password)
        admin.role = UserRole.ADMIN
        admin.primary_hospital_id = hospital_id
        admin.is_active = True

    def _seed_demo_doctors(self, db: Session, hospital_id) -> None:
        cardiology = db.query(Department).filter(Department.hospital_id == hospital_id, Department.code == "CARD").first()
        general = db.query(Department).filter(Department.hospital_id == hospital_id, Department.code == "GEN").first()
        seeds = [
            {
                "email": "dr.arya@citycare.health",
                "full_name": "Dr. Arya Singh",
                "department": cardiology,
                "specialization": "Interventional Cardiology",
                "room_number": "A-201",
            },
            {
                "email": "dr.mehta@citycare.health",
                "full_name": "Dr. Neel Mehta",
                "department": general,
                "specialization": "General Physician",
                "room_number": "B-104",
            },
        ]
        for seed in seeds:
            department = seed["department"]
            if not department:
                continue

            existing = db.query(User).filter(User.email == seed["email"]).first()
            if not existing:
                existing = User(
                    full_name=seed["full_name"],
                    email=seed["email"],
                    password_hash=get_password_hash("Doctor@123"),
                    role=UserRole.DOCTOR,
                    primary_hospital_id=hospital_id,
                    phone="+91 90000 00001",
                )
                db.add(existing)
                db.flush()
            else:
                existing.full_name = existing.full_name or seed["full_name"]
                existing.password_hash = get_password_hash("Doctor@123")
                existing.role = UserRole.DOCTOR
                existing.primary_hospital_id = hospital_id
                existing.phone = existing.phone or "+91 90000 00001"
                existing.is_active = True

            profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == existing.id).first()
            if not profile:
                profile = DoctorProfile(
                    user_id=existing.id,
                    department_id=department.id,
                    hospital_id=hospital_id,
                    specialization=seed["specialization"],
                    room_number=seed["room_number"],
                    experience_years=10,
                    consultation_fee=800,
                )
                db.add(profile)
                continue

            profile.department_id = department.id
            profile.hospital_id = hospital_id
            profile.specialization = seed["specialization"]
            profile.room_number = seed["room_number"]
            profile.experience_years = profile.experience_years or 10
            profile.consultation_fee = profile.consultation_fee or 800


bootstrap_service = BootstrapService()