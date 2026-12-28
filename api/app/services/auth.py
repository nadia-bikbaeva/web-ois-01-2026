from app.models import User
from app.security import hash_password
from app.uow import UnitOfWork


class AuthService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    def register_user(self, email: str, full_name: str, password: str) -> User:
        user = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
        )
        self.uow.users.add(user)
        self.uow.commit()  # дубликат email ловит users_email_key -> Conflict
        return user
