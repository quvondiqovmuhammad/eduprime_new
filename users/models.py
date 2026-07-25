import random
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db.models.signals import post_save
from django.dispatch import receiver

TEST_CATEGORIES = (
    ('ielts', 'IELTS'),
    ('sat', 'SAT'),
    ('dtm', 'DTM'),
    ('milliy', 'Milliy Sertifikat'),
    ('attestatsiya', 'Attestatsiya'),
    ('umumiy', 'Umumiy Rivojlanish')
)

LANGUAGE_CHOICES = (
    ('uz', "O'zbekcha"),
    ('ru', "Русский"),
    ('en', "English"),
    ('qq', "Qaraqalpaqsha"),
)

COUNTRY_CHOICES = (
    ('uz', "O'zbekiston 🇺🇿"),
)

class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('student', "O'quvchi"),
        ('finance', "Moliya bo'limi"),
        ('teacher', "Ustoz (Test tuzuvchi)"),
        ('admin', "Admin (Menejer/Dasturchi)"),
        ('superadmin', "Superadmin (Tizim egasi)"),
    )
    
    # 1. Asosiy ruxsatlar va Identifikatsiya
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='student', verbose_name="Foydalanuvchi turi", db_index=True)
    is_onboarded = models.BooleanField(default=False, verbose_name="Rol tanlanganmi?", help_text="SSO dan keyin rol tanlashni nazorat qiladi.")
    unique_id = models.CharField(max_length=10, unique=True, blank=True, null=True, verbose_name="Unikal ID", db_index=True)
    google_id = models.CharField(max_length=255, null=True, blank=True, unique=True, verbose_name="Google ID")
    oauth_provider = models.CharField(max_length=50, blank=True, null=True, verbose_name="OAuth Provayder (Google)")

    # 2. Profil Ma'lumotlari (Birlashtirilgan)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name="Profil rasmi")
    country = models.CharField(max_length=5, choices=COUNTRY_CHOICES, default='uz', verbose_name="Davlat")
    interface_language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='uz', verbose_name="Interfeys tili")
    
    # 3. Aloqa va xavfsizlik
    phone_number = models.CharField(max_length=20, null=True, blank=True, verbose_name="Telefon raqami")
    telegram_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="Telegram ID/Username")
    is_username_set = models.BooleanField(default=False, verbose_name="Username o'zgartirilganmi?")

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        ordering = ['-date_joined']

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username

    def save(self, *args, **kwargs):
        if not self.unique_id:
            while True:
                new_id = str(random.randint(10000000, 99999999))
                if not CustomUser.objects.filter(unique_id=new_id).exists():
                    self.unique_id = new_id
                    break
        super().save(*args, **kwargs)


# ==========================================
# 1. O'QUVCHI MODELI
# ==========================================
class StudentProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='student_profile')
    target_university = models.CharField(max_length=255, blank=True, null=True, verbose_name="Maqsad qilingan OTM")
    overall_rating_points = models.FloatField(default=0.0, verbose_name="Jami reyting balli")
    overall_trend = models.FloatField(default=0.0, verbose_name="Umumiy o'sish/pasayish", help_text="Masalan: +5.2 yoki -1.5")
    total_tests_taken = models.PositiveIntegerField(default=0, verbose_name="Jami ishlagan testlari")

    def clean(self):
        if self.user.user_type != 'student':
            raise ValidationError("Faqat 'student' roliga ega foydalanuvchi StudentProfile ga ega bo'lishi mumkin.")

    def __str__(self):
        return f"{self.user.username} (Student)"

# ==========================================
# 2. USTOZ MODELI
# ==========================================
class TeacherProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='teacher_profile')
    allowed_categories = models.JSONField(default=list, blank=True, verbose_name="Ruxsat etilgan yo'nalishlar")
    subject_names = models.JSONField(default=list, blank=True, verbose_name="Fanlar")
    bio = models.TextField(blank=True, null=True, verbose_name="Ustoz haqida (Bio)")
    rating = models.FloatField(default=0.0, verbose_name="Reyting")
    is_verified = models.BooleanField(default=False, verbose_name="Tasdiqlangan ustoz")

    def clean(self):
        if self.user.user_type != 'teacher':
            raise ValidationError("Faqat 'teacher' roliga ega foydalanuvchi TeacherProfile ga ega bo'lishi mumkin.")

    def __str__(self):
        return f"{self.user.username} (Teacher)"

# ==========================================
# 3. MOLIYA BO'LIMI MODELI
# ==========================================
class FinanceProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='finance_profile')
    access_level = models.CharField(max_length=50, default='standard', verbose_name="Ruxsat darajasi")
    actions_logged = models.PositiveIntegerField(default=0, verbose_name="Bajarilgan tranzaksiyalar soni")

    def clean(self):
        if self.user.user_type != 'finance':
            raise ValidationError("Faqat 'finance' roliga ega foydalanuvchi FinanceProfile ga ega bo'lishi mumkin.")

    def __str__(self):
        return f"{self.user.username} (Finance)"

# ==========================================
# 4. ADMIN/SUPERADMIN MODELI
# ==========================================
class AdminProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='admin_profile')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name="Mas'ul bo'lim")
    can_manage_users = models.BooleanField(default=False, verbose_name="Foydalanuvchilarni boshqarish huquqi")

    def clean(self):
        if self.user.user_type not in ['admin', 'superadmin']:
            raise ValidationError("Faqat Admin yoki Superadmin bu profilga ega bo'lishi mumkin.")

    def __str__(self):
        return f"{self.user.username} (Admin)"

# ==========================================
# WALLET VA TRANSACTION
# ==========================================
class Wallet(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.balance} UZS"


class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('deposit', 'Kirim'),
        ('withdrawal', 'Chiqim'),
        ('purchase', 'Xarid'),
    )
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    sender = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_transactions')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, db_index=True)
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.wallet.user.username} - {self.transaction_type} - {self.amount}"


class UserCategoryRating(models.Model):
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='category_ratings')
    category = models.CharField(max_length=20, choices=TEST_CATEGORIES, verbose_name="Kategoriya", db_index=True)
    category_rating_points = models.FloatField(default=0.0, verbose_name="Kategoriya bo'yicha ball")
    trend = models.FloatField(default=0.0, verbose_name="O'sish/Pasayish", help_text="Oxirgi testdagi o'zgarish (Masalan: +10 yoki -5)")
    tests_taken_in_category = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('student', 'category')
        verbose_name = "Kategoriya bo'yicha reyting"

    def __str__(self):
        return f"{self.student.username} - {self.get_category_display()}: {self.category_rating_points} ({self.trend})"


# ==========================================
# XAVFSIZ SIGNAL (AKKAUNT YARATILISHI)
# ==========================================
@receiver(post_save, sender=CustomUser)
def manage_user_profiles(sender, instance, created, **kwargs):
    # Har safar saqlanganda hamyon tekshiriladi
    Wallet.objects.get_or_create(user=instance)
    
    if created:
        # Yangi ro'yxatdan o'tganlarning barchasiga StudentProfile beriladi
        StudentProfile.objects.get_or_create(user=instance)
    else:
        # Agar admin foydalanuvchi rolini o'zgartirsa, tegishli profil yaratiladi
        if instance.user_type == 'teacher':
            TeacherProfile.objects.get_or_create(user=instance)
        elif instance.user_type == 'finance':
            FinanceProfile.objects.get_or_create(user=instance)
        elif instance.user_type in ['admin', 'superadmin']:
            AdminProfile.objects.get_or_create(user=instance)