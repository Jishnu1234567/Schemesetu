"""Role-based access control mixins enforced on every protected view."""
from django.contrib.auth.mixins import UserPassesTestMixin

from accounts.models import User


class RoleRequiredMixin(UserPassesTestMixin):
    allowed_roles = ()

    def test_func(self):
        return (
            self.request.user.is_authenticated
            and self.request.user.role in self.allowed_roles
        )


class CitizenRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.CITIZEN,)


class OfficerRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.OFFICER, User.Role.ADMIN)


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.ADMIN,)
