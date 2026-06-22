from django import forms
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm


class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].label = "Eski parol"
        self.fields['new_password1'].label = "Yangi parol"
        self.fields['new_password1'].help_text = "Parol kamida 8 ta belgidan iborat bo'lishi va faqat raqamlardan iborat bo'lmasligi kerak."
        self.fields['new_password2'].label = "Yangi parolni tasdiqlang"
        self.fields['new_password2'].help_text = "Tekshirish uchun parolni qayta kiriting."


class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = "Yangi parol"
        self.fields['new_password1'].help_text = "Parol kamida 8 ta belgidan iborat bo'lishi va faqat raqamlardan iborat bo'lmasligi kerak."
        self.fields['new_password2'].label = "Yangi parolni tasdiqlang"
        self.fields['new_password2'].help_text = "Tekshirish uchun parolni qayta kiriting."