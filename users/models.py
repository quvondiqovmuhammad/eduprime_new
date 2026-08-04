import random
from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

TEST_CATEGORIES = (
    ('ielts', 'IELTS'),
    ('sat', 'SAT'),
    ('dtm', 'DTM'),
    ('milliy', 'Milliy Sertifikat'),
    ('attestatsiya', 'Attestatsiya'),
    ('umumiy', 'Umumiy Rivojlanish')
)

SUBJECT_CHOICES = (
    ('Arab tili', 'Arab tili'),
    ('Biologiya', 'Biologiya'),
    ("Boshlang'ich ta'lim", "Boshlang'ich ta'lim"),
    ("Chaqiriqqacha boshlang'ich tayyorgarlik", "Chaqiriqqacha boshlang'ich tayyorgarlik"),
    ('Chizmachilik', 'Chizmachilik'),
    ('Fizika', 'Fizika'),
    ('Fransuz tili', 'Fransuz tili'),
    ('Geografiya', 'Geografiya'),
    ('Huquq', 'Huquq'),
    ('Informatika va axborot texnologiyalari', 'Informatika va axborot texnologiyalari'),
    ('Ingliz tili', 'Ingliz tili'),
    ('Iqtisodiy bilim asoslari', 'Iqtisodiy bilim asoslari'),
    ('Jismoniy tarbiya', 'Jismoniy tarbiya'),
    ('Kimyo', 'Kimyo'),
    ('Koreys tili', 'Koreys tili'),
    ('Logopediya va oligofrenopedagogika', 'Logopediya va oligofrenopedagogika'),
    ("Maktabgacha ta'lim", "Maktabgacha ta'lim"),
    ('Matematika', 'Matematika'),
    ('Musiqa madaniyati', 'Musiqa madaniyati'),
    ('Nemis tili', 'Nemis tili'),
    ('Ona tili va adabiyot', 'Ona tili va adabiyot'),
    ('Psixologiya', 'Psixologiya'),
    ('Qoraqalpoq tili va adabiyoti', 'Qoraqalpoq tili va adabiyoti'),
    ('Qozoq tili va adabiyoti', 'Qozoq tili va adabiyoti'),
    ("Qirg'iz tili va adabiyoti", "Qirg'iz tili va adabiyoti"),
    ('Rus tili va adabiyoti', 'Rus tili va adabiyoti'),
    ('Tarbiya', 'Tarbiya'),
    ('Tarix', 'Tarix'),
    ("Tasviriy san'at", "Tasviriy san'at"),
    ('Texnologiya', 'Texnologiya'),
    ('Tojik tili va adabiyoti', 'Tojik tili va adabiyoti'),
    ('Turkman tili va adabiyoti', 'Turkman tili va adabiyoti'),
    ('Xitoy tili', 'Xitoy tili'),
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

class CustomUserManager(UserManager):
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not email:
            raise ValueError('Email manzili kiritilishi shart')
        return super().create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        if not email:
            raise ValueError('Email manzili kiritilishi shart')
        extra_fields.setdefault('user_type', 'admin')
        return super().create_superuser(username, email, password, **extra_fields)

class CustomUser(AbstractUser):
    objects = CustomUserManager()
    
    email = models.EmailField(unique=True, null=True, verbose_name="Email manzili")
    REQUIRED_FIELDS = ['email']
    USER_TYPE_CHOICES = (
        ('student', "O'quvchi"),
        ('finance', "Moliya bo'limi"),
        ('teacher', "Ustoz (Test tuzuvchi)"),
        ('admin', "Admin (Menejer/Dasturchi)"),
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
        
        if self.email == "":
            self.email = None
            
        super().save(*args, **kwargs)

@receiver(pre_save, sender=CustomUser)
def enforce_single_superuser(sender, instance, **kwargs):
    if instance.is_superuser:
        # Boshqa barcha superuserlarni oddiy foydalanuvchiga tushirish
        qs = CustomUser.objects.filter(is_superuser=True)
        if instance.pk:
            qs = qs.exclude(pk=instance.pk)
        qs.update(is_superuser=False)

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
    subject = models.CharField(max_length=100, choices=SUBJECT_CHOICES, blank=True, null=True, verbose_name="Fan")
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
    # Bo'sh profile (hozircha qo'shimcha maydonlar yo'q)

    def clean(self):
        if self.user.user_type != 'admin':
            raise ValidationError("Faqat Admin roliga ega foydalanuvchi bu profilga ega bo'lishi mumkin.")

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
        elif instance.user_type == 'admin':
            AdminProfile.objects.get_or_create(user=instance)

# ==========================================
# 7. EXAM PERMISSION MODELI
# ==========================================
class ExamPermission(models.Model):
    """Explicitly stores which teachers are attached to which exam types."""
    teacher = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='exam_permissions')
    exam_type = models.CharField(max_length=50, verbose_name="Test turi")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('teacher', 'exam_type')

    def __str__(self):
        return f"{self.teacher.username} - {self.exam_type}"
