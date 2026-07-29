from django.test import TestCase
from django.contrib.auth import get_user_model

class SuperuserCreationTests(TestCase):
    def test_create_superuser_sets_user_type_admin(self):
        """
        Regression test: ensure create_superuser explicitly sets user_type='admin'
        instead of defaulting to 'student'.
        """
        User = get_user_model()
        superuser = User.objects.create_superuser(
            username='test_super',
            email='super@example.com',
            password='testpass123'
        )
        
        self.assertTrue(superuser.is_superuser)
        self.assertTrue(superuser.is_staff)
        self.assertEqual(superuser.user_type, 'admin')
