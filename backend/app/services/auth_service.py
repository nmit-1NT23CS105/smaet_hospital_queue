from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User, UserRole


class AuthService:
    def register_user(
        self,
        db: Session,
        *,
        full_name: str,
        email: str,
        password: str,
        role: UserRole,
        phone: str | None = None,
        primary_hospital_id=None,
        allow_staff: bool = False,
    ) -> User:
        existing_user = db.query(User).filter(User.email == email.lower()).first()
        if existing_user:
            raise ValueError("Email is already registered")
        if role in {UserRole.DOCTOR, UserRole.ADMIN} and not allow_staff:
            raise ValueError("Only patients can self-register")

        user = User(
            full_name=full_name,
            email=email.lower(),
            password_hash=get_password_hash(password),
            phone=phone,
            role=role,
            primary_hospital_id=primary_hospital_id,
        )
        db.add(user)
        db.flush()
        return user

    def authenticate(self, db: Session, *, email: str, password: str) -> tuple[User, str]:
        user = db.query(User).filter(User.email == email.lower()).first()
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        if not user.is_active:
            raise ValueError("User account is disabled")
        return user, create_access_token(str(user.id))


auth_service = AuthService()
