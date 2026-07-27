from django.db import models
from django.conf import settings
from cloudinary.models import CloudinaryField
from core.models import BaseTestAttempt, BaseStudentAnswer, BaseTestResult

class AttestatsiyaTest(models.Model):
    STATUS_CHOICES = [
        ('active', 'Aktiv'),
        ('inactive', 'Noaktiv'),
    ]
    title = models.CharField(max_length=255, verbose_name="Test nomi")
    subject_name = models.CharField(max_length=100, verbose_name="Fan nomi", blank=True, null=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='authored_attestatsiya_tests', verbose_name="Muallif (Ustoz)")
    description = models.TextField(verbose_name="Test haqida ma'lumot")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Narxi (UZS)", help_text="Bepul bo'lsa 0 qoldiring")
    cover_image = models.ImageField(upload_to='attestatsiya/test_covers/', blank=True, null=True, verbose_name="Muqova rasm")
    youtube_link = models.URLField(max_length=500, blank=True, null=True, verbose_name="Video yechim (YouTube)")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active', verbose_name="Test holati")
    time_limit = models.IntegerField(default=120, help_text="Test ishlash vaqti (daqiqa)")
    created_at = models.DateTimeField(auto_now_add=True)

    MAX_QUESTIONS = 50

    class Meta:
        verbose_name = "Attestatsiya Testi"
        verbose_name_plural = "1. Attestatsiya Testlari"

    def __str__(self):
        return self.title

class AttestatsiyaQuestion(models.Model):
    test = models.ForeignKey(AttestatsiyaTest, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField(verbose_name="Savol matni")
    image = models.ImageField(upload_to='attestatsiya/questions/images/', blank=True, null=True, verbose_name="Rasm")
    order = models.PositiveIntegerField(default=0, verbose_name="Tartib raqami")

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Savol"
        verbose_name_plural = "2. Savollar"
        constraints = [
            models.CheckConstraint(condition=models.Q(order__gte=1) & models.Q(order__lte=50), name='valid_order')
        ]

    def __str__(self):
        return f"{self.test.title} - {self.text[:30]}..."

class AttestatsiyaAnswer(models.Model):
    question = models.ForeignKey(AttestatsiyaQuestion, on_delete=models.CASCADE, related_name='answers')
    text = models.CharField(max_length=255, verbose_name="Javob matni")
    is_correct = models.BooleanField(default=False, verbose_name="To'g'ri javobmi?")

    class Meta:
        verbose_name = "Javob"
        verbose_name_plural = "3. Javoblar"

    def __str__(self):
        return self.text

class AttestatsiyaTestAttempt(BaseTestAttempt):
    """Attestatsiya test topshirish urinishi"""
    test = models.ForeignKey(AttestatsiyaTest, on_delete=models.CASCADE, related_name='attempts')

    class Meta:
        verbose_name = "Test urinishi"
        verbose_name_plural = "4. Test urinishlari"
        ordering = ['-started_at']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'test'],
                condition=models.Q(completed_at__isnull=True),
                name='attestatsiya_one_open_attempt_per_student_test'
            )
        ]

    def __str__(self):
        if self.is_submitted:
            return f"{self.student.username} - {self.test.title} (Topshirilgan)"
        return f"{self.student.username} - {self.test.title} (Jarayonda)"

class AttestatsiyaStudentAnswer(BaseStudentAnswer):
    """Attestatsiya o'quvchi javobi"""
    attempt = models.ForeignKey(AttestatsiyaTestAttempt, on_delete=models.CASCADE, related_name='student_answers')
    question = models.ForeignKey(AttestatsiyaQuestion, on_delete=models.CASCADE)
    selected_answer = models.ForeignKey(AttestatsiyaAnswer, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "O'quvchi javobi"
        verbose_name_plural = "O'quvchi javoblari"
        constraints = [
            models.UniqueConstraint(fields=['attempt', 'question'], name='unique_attestatsiya_answer')
        ]

    def __str__(self):
        return f"{'✓' if self.is_correct else '✗'} {self.question.text[:50]}"

class AttestatsiyaTestResult(BaseTestResult):
    """Attestatsiya test natijasi"""
    attempt = models.OneToOneField(AttestatsiyaTestAttempt, on_delete=models.CASCADE, related_name='result')

    class Meta:
        verbose_name = "Test natijasi"
        verbose_name_plural = "5. Test natijalari"
        ordering = ['-graded_at']

    def __str__(self):
        return f"{self.attempt.student.username} - {self.percentage}%"


def create_attestatsiya_test_result(attempt):
    """Attestatsiya test natijasini hisoblash va yaratish"""
    from django.db import transaction
    
    with transaction.atomic():
        # Barcha javoblarni olish
        student_answers = attempt.student_answers.all()
        total_questions = attempt.test.questions.count()
        
        # Hisoblash
        correct_count = student_answers.filter(is_correct=True).count()
        incorrect_count = student_answers.filter(is_correct=False).count()
        unanswered_count = total_questions - student_answers.count()
        
        # Foiz hisoblash
        percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0
        
        # Ball hisoblash
        score = 0
        for answer in student_answers.filter(is_correct=True):
            score += answer.question.points if hasattr(answer.question, 'points') else 1
        
        # TestAttempt ni yangilash
        attempt.score = score
        attempt.is_passed = percentage >= 60
        attempt.save(update_fields=['score', 'is_passed'])
        
        # TestResult yaratish (yoki yangilash)
        result, created = AttestatsiyaTestResult.objects.update_or_create(
            attempt=attempt,
            defaults={
                'total_questions': total_questions,
                'correct_count': correct_count,
                'incorrect_count': incorrect_count,
                'unanswered_count': unanswered_count,
                'percentage': round(percentage, 2)
            }
        )
        
        return result

class AttestatsiyaPurchase(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='purchased_attestatsiya_tests')
    test = models.ForeignKey(AttestatsiyaTest, on_delete=models.CASCADE, related_name='purchases')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'test')
        verbose_name = "Test xaridi"
        verbose_name_plural = "6. Test xaridlari"

    def __str__(self):
        return f"{self.student.username} - {self.test.title}"


class AttestatsiyaLesson(models.Model):
    test = models.OneToOneField(
        AttestatsiyaTest,
        on_delete=models.CASCADE,
        related_name='lesson',
        verbose_name="Bog'liq test",
    )
    title = models.CharField(max_length=255, verbose_name="Dars nomi")
    video = CloudinaryField(
        'video',
        resource_type='video',
        blank=True,
        null=True,
        help_text="MP4 yoki MOV formatida yuklang. Cloudinary avtomatik HLS ga o'giradi.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Dars videosi"
        verbose_name_plural = "7. Dars videolari"

    def __str__(self):
        return f"{self.test.title} — {self.title}"

    def get_hls_url(self):
        if not self.video:
            return None
        import cloudinary.utils
        public_id = str(self.video)
        if '.' in public_id.split('/')[-1]:
            public_id = public_id.rsplit('.', 1)[0]
        url, _ = cloudinary.utils.cloudinary_url(
            public_id,
            resource_type='video',
            format='m3u8',
            streaming_profile='full_hd',
            quality='auto',
        )
        return url

    def get_video_url(self):
        if self.video:
            return self.video.url
        return None
