import random

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver


class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('student', "O'quvchi"),
        ('finance', "Moliya bo'limi"),
        ('teacher', "Ustoz (Test tuzuvchi)"),
        ('admin', "Admin (Menejer/Dasturchi)"),
        ('superadmin', "Superadmin (Tizim egasi)"),
    )
    SUBJECT_CHOICES = [
        ('matematika', 'Matematika'),
        ('fizika', 'Fizika'),
        ('kimyo', 'Kimyo'),
        ('biologiya', 'Biologiya'),
        ('tarix', 'Tarix'),
        ('ona_tili', 'Ona tili va Adabiyot'),
        ('ingliz_tili', 'Ingliz tili'),
        ('rus_tili', 'Rus tili'),
        ('geografiya', 'Geografiya'),
        ('informatika', 'Informatika (Dasturlash)'),
        ('boshqa', 'Boshqa'),
    ]
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='student', verbose_name="Foydalanuvchi turi")
    unique_id = models.CharField(max_length=10, unique=True, blank=True, null=True, verbose_name="Unikal ID")
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES, blank=True, null=True, verbose_name="Mutaxassislik (Fan)")

    # Google SSO uchun (O'zgarmas ID)
    google_id = models.CharField(
        max_length=255, 
        null=True, 
        blank=True, 
        unique=True, 
        verbose_name="Google ID"
    )
    
    # Aloqa va Profil
    phone_number = models.CharField(
        max_length=20, 
        null=True, 
        blank=True, 
        verbose_name="Telefon raqami"
    )
    avatar = models.ImageField(
        upload_to='avatars/', 
        null=True, 
        blank=True, 
        verbose_name="Profil rasmi"
    )
    
    # Moliya
    balance = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0.00, 
        verbose_name="Balans (UZS)"
    )

    is_username_set = models.BooleanField(
        default=False,
        verbose_name="Username o'zgartirilganmi?"
    )

    # Texnik (Admin panelda ko'rinishi uchun)
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="Ro'yxatdan o'tgan sana"
    )

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        ordering = ['-created_at']

    def __str__(self):
        # Ism va familiya bo'lsa uni qaytaradi, bo'lmasa usernameni
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username

    def save(self, *args, **kwargs):
        # Qat'iy qoida: Agar foydalanuvchi ustoz bo'lmasa, fani bo'lishi mumkin emas.
        if self.user_type != 'teacher':
            self.subject = None
        if not self.unique_id:
            # Auto-generate a unique 8-digit code
            while True:
                new_id = str(random.randint(10000000, 99999999))
                if not CustomUser.objects.filter(unique_id=new_id).exists():
                    self.unique_id = new_id
                    break
        super().save(*args, **kwargs)


class Wallet(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Wallet - {self.balance} UZS"


class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('deposit', 'Kirim'),
        ('withdrawal', 'Chiqim'),
        ('purchase', 'Xarid'),
    )
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    sender = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_transactions', verbose_name="Jo'natuvchi (Xodim/Tizim)")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.wallet.user.username} - {self.transaction_type} - {self.amount}"


@receiver(post_save, sender=CustomUser)
def create_user_wallet(sender, instance, created, **kwargs):
    if created:
        Wallet.objects.create(user=instance)