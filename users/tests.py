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

from django.urls import reverse
from django.core.signing import dumps

class StaffSessionManagementTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.teacher = self.User.objects.create_user(
            username='teacher1', email='t@example.com', password='pass', user_type='teacher'
        )
        self.student = self.User.objects.create_user(
            username='student1', email='s@example.com', password='pass', user_type='student'
        )

    def test_staff_login_sets_session_expiry_and_cookie(self):
        session = self.client.session
        session['pending_2fa_user_id'] = self.teacher.id
        import time
        session['pending_2fa_timestamp'] = time.time()
        session.save()
        
        response = self.client.post(reverse('users:confirm_password'), {'password': 'pass'})
        
        self.assertRedirects(response, reverse('users:dashboard_dispatcher'), fetch_redirect_response=False)
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.assertIn('staff_identity_token', response.cookies)
        self.assertTrue(response.cookies['staff_identity_token']['httponly'])
        self.assertEqual(response.cookies['staff_identity_token']['max-age'], 30*86400)

    def test_student_login_does_not_set_cookie_or_expiry(self):
        session = self.client.session
        session['pending_2fa_user_id'] = self.student.id
        import time
        session['pending_2fa_timestamp'] = time.time()
        session.save()
        
        response = self.client.post(reverse('users:confirm_password'), {'password': 'pass'})
        self.assertRedirects(response, reverse('users:dashboard_dispatcher'), fetch_redirect_response=False)
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.assertNotIn('staff_identity_token', response.cookies)

    def test_browser_reopen_home_redirects_to_confirm(self):
        token = dumps({'user_id': self.teacher.id})
        self.client.cookies['staff_identity_token'] = token
        
        response = self.client.get(reverse('users:home'))
        self.assertRedirects(response, reverse('users:confirm_password'))
        self.assertEqual(self.client.session['pending_2fa_user_id'], self.teacher.id)

    def test_browser_reopen_login_redirects_to_confirm(self):
        token = dumps({'user_id': self.teacher.id})
        self.client.cookies['staff_identity_token'] = token
        
        response = self.client.get(reverse('users:login'))
        self.assertRedirects(response, reverse('users:confirm_password'))

    def test_no_identity_cookie_home(self):
        response = self.client.get(reverse('users:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

    def test_tampered_cookie_ignored(self):
        self.client.cookies['staff_identity_token'] = "invalid_token_format"
        response = self.client.get(reverse('users:home'))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('pending_2fa_user_id', self.client.session)


class ProfileViewTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.student = self.User.objects.create_user(
            username='student1', email='s@example.com', password='pass', user_type='student', first_name='Student'
        )
        self.student2 = self.User.objects.create_user(
            username='student2', email='s2@example.com', password='pass', user_type='student'
        )
        self.teacher = self.User.objects.create_user(
            username='teacher1', email='t@example.com', password='pass', user_type='teacher'
        )
        self.admin = self.User.objects.create_user(
            username='admin1', email='a@example.com', password='pass', user_type='admin'
        )
        
        # Create some wallet and transaction data for student1
        from users.models import Wallet, Transaction
        Wallet.objects.filter(user=self.student).delete()
        self.wallet1 = Wallet.objects.create(user=self.student, balance=50000)
        Transaction.objects.create(wallet=self.wallet1, amount=10000, transaction_type='deposit', description='Test')
        
        Wallet.objects.filter(user=self.student2).delete()
        self.wallet2 = Wallet.objects.create(user=self.student2, balance=20000)
        Transaction.objects.create(wallet=self.wallet2, amount=5000, transaction_type='deposit', description='Test 2')

    def test_profile_access_all_roles(self):
        """Har bir rol /profil/ ga kira olishi kerak va 200 qaytarishi kerak."""
        for user in [self.student, self.teacher, self.admin]:
            self.client.login(username=user.username, password='pass')
            response = self.client.get(reverse('users:profile'))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['user'], user)
            self.client.logout()

    def test_profile_template_branching(self):
        """Rolga qarab to'g'ri template ishlatilishini tekshirish."""
        # 1. Student public templatni olishi kerak
        self.client.login(username='student1', password='pass')
        response = self.client.get(reverse('users:profile'))
        self.assertTemplateUsed(response, 'users/profile.html')
        self.assertTemplateUsed(response, 'base.html')
        self.assertTemplateNotUsed(response, 'users/profile_panel.html')
        self.assertTemplateNotUsed(response, 'boshqaruv/base_panel.html')
        self.assertContains(response, 'Xavf zonasi')
        self.assertContains(response, 'Hamyon')
        self.client.logout()

        # 2. Staff admin-panel templatni olishi kerak
        self.client.login(username='admin1', password='pass')
        response = self.client.get(reverse('users:profile'))
        self.assertTemplateUsed(response, 'users/profile_panel.html')
        self.assertTemplateUsed(response, 'boshqaruv/base_panel.html')
        self.assertTemplateNotUsed(response, 'users/profile.html')
        self.assertNotContains(response, 'Xavf zonasi')
        self.assertNotContains(response, 'Hamyon')
        self.client.logout()

        # 3. Ustoz Hamyon ni ko'rishi kerak, Xavf zonasi yo'q
        self.client.login(username='teacher1', password='pass')
        response = self.client.get(reverse('users:profile'))
        self.assertNotContains(response, 'Xavf zonasi')
        self.assertContains(response, 'Hamyon')
        self.assertContains(response, 'Test Ruxsatlari')
        self.assertContains(response, 'Yaratilgan Testlar')
        self.client.logout()

    def test_delete_account_endpoint_protection(self):
        """Student bo'lmagan roldagilar delete endpointga POST qila olmasligini tekshirish."""
        # Student o'z hisobini o'chira oladi (302 redirect bo'ladi va is_active=False bo'ladi)
        self.client.login(username='student2', password='pass')
        response = self.client.post(reverse('users:delete_account'))
        self.assertEqual(response.status_code, 302)
        self.student2.refresh_from_db()
        self.assertFalse(self.student2.is_active)
        self.client.logout()

        # Ustoz yoki Admin uchun PermissionDenied qaytishi kerak (403)
        self.client.login(username='admin1', password='pass')
        response = self.client.post(reverse('users:delete_account'))
        self.assertEqual(response.status_code, 403)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)  # O'chirilmagan
        self.client.logout()

    def test_student_data_isolation(self):
        """Student o'zining profilida faqat o'zining ma'lumotlarini (tranzaksiyalar) ko'rishi kerak."""
        self.client.login(username='student1', password='pass')
        response = self.client.get(reverse('users:profile'))
        self.assertEqual(response.status_code, 200)
        
        # Check wallet balance is student1's balance
        self.assertEqual(response.context['wallet'].balance, 50000)
        
        # Check transactions are only student1's
        transactions = response.context['transactions']
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0].amount, 10000)
        
    def test_profile_edit_ignores_restricted_fields(self):
        """Profilni tahrirlashda restricted maydonlar (user_type, is_active) o'zgartirilmasligini tasdiqlash."""
        self.client.login(username='student1', password='pass')
        
        # POST with restricted fields
        response = self.client.post(reverse('users:profile'), {
            'update_profile': '1',
            'first_name': 'NewName',
            'last_name': 'NewLast',
            'user_type': 'admin',  # Should be ignored
            'is_active': False,    # Should be ignored
        })
        
        self.assertEqual(response.status_code, 302)  # Redirects to profile on success
        
        self.student.refresh_from_db()
        # Allowed fields changed
        self.assertEqual(self.student.first_name, 'NewName')
        self.assertEqual(self.student.last_name, 'NewLast')
        # Restricted fields untouched
        self.assertEqual(self.student.user_type, 'student')
        self.assertTrue(self.student.is_active)

class TeacherDashboardTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.teacher = self.User.objects.create_user(username='teacherdash', email='teacherdash@example.com', password='123', user_type='teacher')
        self.student = self.User.objects.create_user(username='studentdash', email='studentdash@example.com', password='123', user_type='student')
        self.student2 = self.User.objects.create_user(username='studentdash2', email='studentdash2@example.com', password='123', user_type='student')
        
        from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt
        # Create two tests
        self.test1 = AttestatsiyaTest.objects.create(title="Test 1", author=self.teacher, status='active', price=0)
        self.test2 = AttestatsiyaTest.objects.create(title="Test 2", author=self.teacher, status='active', price=0)
        
        # Student 1 attempts test 1 and test 2
        AttestatsiyaTestAttempt.objects.create(test=self.test1, student=self.student, is_submitted=True)
        AttestatsiyaTestAttempt.objects.create(test=self.test2, student=self.student, is_submitted=True)
        
        # Student 2 attempts test 1
        AttestatsiyaTestAttempt.objects.create(test=self.test1, student=self.student2, is_submitted=True)

    def test_teacher_dashboard_stats_and_layout(self):
        self.client.login(username='teacherdash', password='123')
        response = self.client.get(reverse('users:teacher_dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # 1. Renders using base_panel.html
        self.assertTemplateUsed(response, 'boshqaruv/base_panel.html')
        self.assertContains(response, 'sidebar')
        
        # 2. Stats compute correctly
        self.assertEqual(response.context['unique_solvers'], 2)  # Two distinct students
        self.assertEqual(response.context['total_attempts_count'], 3)  # Three total attempts

        
        # 3. Dark mode toggle works (present in base_panel)
        self.assertContains(response, 'darkModeToggle')
        
        # 4. Regression checks
        self.assertContains(response, 'Umumiy Daromad')
        self.assertContains(response, 'Faol Testlar')
        self.assertContains(response, 'Mening Testlarim')
        self.assertContains(response, 'Yangi Test Yaratish')
