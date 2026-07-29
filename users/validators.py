import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

class GooglePasswordValidator:
    def validate(self, password, user=None):
        if not re.search(r'[A-Z]', password):
            raise ValidationError(
                _("Parolda kamida bitta katta harf (A-Z) bo'lishi kerak."),
                code='password_no_upper',
            )
        if not re.search(r'[a-z]', password):
            raise ValidationError(
                _("Parolda kamida bitta kichik harf (a-z) bo'lishi kerak."),
                code='password_no_lower',
            )
        if not re.search(r'\d', password):
            raise ValidationError(
                _("Parolda kamida bitta raqam (0-9) bo'lishi kerak."),
                code='password_no_digit',
            )
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _("Parolda kamida bitta maxsus belgi bo'lishi kerak."),
                code='password_no_special',
            )

    def get_help_text(self):
        return _(
            "Parolingiz kamida bitta katta harf, bitta kichik harf, bitta raqam va bitta maxsus belgidan iborat bo'lishi kerak."
        )
