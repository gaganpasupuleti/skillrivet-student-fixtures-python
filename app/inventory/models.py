from flask_login import UserMixin


class User(UserMixin):
    def __init__(self, user_id: int, username: str, role: str, is_active: bool = True):
        self.id = user_id
        self.username = username
        self.role = role
        self._is_active = is_active

    @property
    def is_active(self):
        return self._is_active

    def can_manage(self) -> bool:
        return self.role == "admin"