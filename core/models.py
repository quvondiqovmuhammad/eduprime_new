from django.db import models
from django.conf import settings
from django.utils import timezone


class BaseTestAttempt(models.Model):
    """Test topshirish urinishi uchun abstract model"""
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='%(class)s_attempts')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.IntegerField(null=True, blank=True)
    is_passed = models.BooleanField(null=True, blank=True)
    is_submitted = models.BooleanField(default=False)
    is_late = models.BooleanField(default=False)

    class Meta:
        abstract = True

    def __str__(self):
        if self.is_submitted:
            return f"{self.student.username} - (Topshirilgan)"
        return f"{self.student.username} - (Jarayonda)"


class BaseStudentAnswer(models.Model):
    """O'quvchi javobi uchun abstract model"""
    is_correct = models.BooleanField(default=False)

    class Meta:
        abstract = True

    def __str__(self):
        return f"{'✓' if self.is_correct else '✗'}"


class BaseTestResult(models.Model):
    """Test natijasi uchun abstract model"""
    total_questions = models.IntegerField()
    correct_count = models.IntegerField()
    incorrect_count = models.IntegerField()
    unanswered_count = models.IntegerField()
    percentage = models.FloatField()
    graded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.percentage}%"


class TeacherSubjectPermission(models.Model):
    """O'qituvchi-fan ruxsati (admin tomonidan boshqariladi)"""
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subject_permissions')
    app_label = models.CharField(max_length=50, choices=[
        ('dtm', 'DTM'),
        ('ielts', 'IELTS'),
        ('sat', 'SAT'),
        ('milliy', 'Milliy sertifikat'),
        ('attestatsiya', 'Attestatsiya'),
    ])
    subject = models.CharField(max_length=100, blank=True)  # ixtiyoriy: aniq fan
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='granted_permissions')
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('teacher', 'app_label', 'subject')
        verbose_name = "O'qituvchi-fan ruxsati"
        verbose_name_plural = "O'qituvchi-fan ruxsatlari"

    def __str__(self):
        if self.subject:
            return f"{self.teacher.username} -> {self.app_label}/{self.subject}"
        return f"{self.teacher.username} -> {self.app_label}"