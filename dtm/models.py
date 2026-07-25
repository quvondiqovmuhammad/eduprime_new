from django.db import models

class DTMSubject(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class DTMExam(models.Model):
    title = models.CharField(max_length=255)
    duration = models.IntegerField(help_text="Duration in minutes")
    
    def __str__(self):
        return self.title

class DTMBlock(models.Model):
    exam = models.ForeignKey(DTMExam, on_delete=models.CASCADE, related_name='blocks')
    subject = models.ForeignKey(DTMSubject, on_delete=models.CASCADE, related_name='blocks')
    is_compulsory = models.BooleanField(default=False)
    points_per_question = models.FloatField(default=1.1)

    def __str__(self):
        return f"{self.exam.title} - {self.subject.name}"

class DTMQuestion(models.Model):
    block = models.ForeignKey(DTMBlock, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.CharField(max_length=1, choices=(('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')))

    def __str__(self):
        return self.text[:50]
