from django.db import models

class IELTSExam(models.Model):
    title = models.CharField(max_length=255)
    
    def __str__(self):
        return self.title

class IELTSSection(models.Model):
    SECTION_CHOICES = (
        ('Listening', 'Listening'),
        ('Reading', 'Reading'),
        ('Writing', 'Writing'),
        ('Speaking', 'Speaking')
    )
    exam = models.ForeignKey(IELTSExam, on_delete=models.CASCADE, related_name='sections')
    section_type = models.CharField(max_length=20, choices=SECTION_CHOICES)

    def __str__(self):
        return f"{self.exam.title} - {self.section_type}"

class IELTSQuestion(models.Model):
    section = models.ForeignKey(IELTSSection, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    audio_file = models.FileField(upload_to='ielts_audio/', blank=True, null=True)
    question_type = models.CharField(max_length=100)

    def __str__(self):
        return self.text[:50]
