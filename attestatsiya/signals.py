from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import AttestatsiyaTestResult
from users.models import StudentProfile, UserCategoryRating

@receiver(post_save, sender=AttestatsiyaTestResult)
def award_points_on_test_completion(sender, instance, created, **kwargs):
    """
    Automatically update Student XP and Category Rating when a test is finished.
    Awards 5 XP per correct answer to the student's overall and attestatsiya category ratings.
    """
    if created and instance.attempt.student.user_type == 'student':
        try:
            # Calculate XP (5 points per correct answer)
            xp_earned = float(instance.correct_count) * 5.0

            # 1. Update overall student profile rating
            profile = instance.attempt.student.student_profile
            profile.overall_rating_points += xp_earned
            profile.total_tests_taken += 1
            profile.overall_trend += 0.1
            profile.save()

            # 2. Update specific category rating (Attestatsiya)
            category_rating, _ = UserCategoryRating.objects.get_or_create(
                student=instance.attempt.student,
                category='attestatsiya'
            )
            category_rating.category_rating_points += xp_earned
            category_rating.tests_taken_in_category += 1
            category_rating.trend += 0.1
            category_rating.save()
        except Exception as e:
            print(f"Error awarding points: {e}")
