from django.db import models
from django.conf import settings
from cloudinary.models import CloudinaryField


class Test(models.Model):
    STATUS_CHOICES = [
        ('active', 'Aktiv'),
        ('inactive', 'Noaktiv'),
    ]
    title = models.CharField(max_length=255, verbose_name="Test nomi")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='authored_tests', verbose_name="Muallif (Ustoz)")
    description = models.TextField(verbose_name="Test haqida ma'lumot")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Narxi (UZS)", help_text="Bepul bo'lsa 0 qoldiring")
    cover_image = models.ImageField(upload_to='test_covers/', blank=True, null=True, verbose_name="Muqova rasm")
    youtube_link = models.URLField(max_length=500, blank=True, null=True, verbose_name="Video yechim (YouTube)")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active', verbose_name="Test holati")
    is_active = models.BooleanField(default=True, verbose_name="Faol")
    time_limit = models.IntegerField(default=120, help_text="Test ishlash vaqti (daqiqa)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Test"
        verbose_name_plural = "Testlar"

    def __str__(self):
        return self.title


class Question(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField(verbose_name="Savol matni")
    image = models.ImageField(upload_to='questions/images/', blank=True, null=True, verbose_name="Rasm")
    order = models.PositiveIntegerField(default=0, verbose_name="Tartib raqami")

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Savol"
        verbose_name_plural = "Savollar"

    def __str__(self):
        return f"{self.test.title} - {self.text[:30]}..."


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.CharField(max_length=255, verbose_name="Javob matni")
    is_correct = models.BooleanField(default=False, verbose_name="To'g'ri javobmi?")

    class Meta:
        verbose_name = "Javob"
        verbose_name_plural = "Javoblar"

    def __str__(self):
        return self.text


class TestResult(models.Model):
    student = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE, related_name='test_results')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='results')
    correct_answers = models.IntegerField(default=0)
    total_questions = models.IntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Test natijasi"
        verbose_name_plural = "Test natijalari"
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.student.username} - {self.test.title} ({self.percentage}%)"


class StudentAnswer(models.Model):
    result = models.ForeignKey(TestResult, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.CharField(max_length=20, null=True, blank=True)
    is_correct = models.BooleanField(default=False)

    class Meta:
        verbose_name = "O'quvchi javobi"
        verbose_name_plural = "O'quvchi javoblari"

    def __str__(self):
        return f"Result {self.result.id} - Question {self.question.order}"


class TestPurchase(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='purchased_tests')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='purchases')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'test')
        verbose_name = "Test xaridi"
        verbose_name_plural = "Test xaridlari"

    def __str__(self):
        return f"{self.student.username} bought {self.test.title}"


class Lesson(models.Model):
    """
    Optional lesson video linked to a Test.
    The video is stored and streamed via Cloudinary.
    Upload videos through Django admin or a teacher upload view.
    """
    test = models.OneToOneField(
        Test,
        on_delete=models.CASCADE,
        related_name='lesson',
        verbose_name="Bog'liq test",
    )
    title = models.CharField(max_length=255, verbose_name="Dars nomi")

    # CloudinaryField stores the Cloudinary public_id.
    # Use resource_type='video' so Cloudinary transcodes and streams it
    # via HLS/DASH for adaptive bitrate delivery.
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
        verbose_name_plural = "Dars videolari"

    def __str__(self):
        return f"{self.test.title} — {self.title}"

    def get_hls_url(self):
        """
        Return a Cloudinary adaptive HLS (.m3u8) URL for smooth,
        quality-adaptive streaming. Requires Cloudinary to have
        processed the video (happens automatically on first access).

        Transformations applied:
          - streaming_profile: full_hd  → generates 360p/480p/720p/1080p renditions
          - format: m3u8                → HLS manifest
          - quality: auto               → Cloudinary picks the best quality/bitrate
        """
        if not self.video:
            return None
        import cloudinary.utils
        public_id = str(self.video)  # CloudinaryField stores the public_id as string
        # Strip any extension Cloudinary may have appended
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
        """Return the plain Cloudinary MP4 URL (fallback for non-HLS browsers)."""
        if self.video:
            return self.video.url
        return None
