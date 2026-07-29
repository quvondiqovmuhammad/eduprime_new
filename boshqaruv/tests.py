from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from users.models import AdminProfile, Wallet, Transaction
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt
from core.models import TeacherSubjectPermission
import json

User = get_user_model()


class BoshqaruvAccessTests(TestCase):
    """Test boshqaruv paneliga kirish huquqlari"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin yaratish (Django superuser)
        self.superadmin = User.objects.create_user(
            username='superadmin',
            password='testpass123',
            user_type='admin'  # user_type admin bo'lsa ham is_superuser=True bo'lsa superadmin hisoblanadi
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Admin (user_type='admin')
        self.admin_user = User.objects.create_user(
            username='admin_user',
            password='testpass123',
            user_type='admin'
        )
        
        # Student
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            user_type='student'
        )
        
        # Teacher
        self.teacher = User.objects.create_user(
            username='teacher',
            password='testpass123',
            user_type='teacher'
        )
    
    def test_student_cannot_access_boshqaruv(self):
        """Student /boshqaruv/ ga kira olmasligi kerak"""
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)
    
    def test_teacher_cannot_access_boshqaruv(self):
        """Teacher /boshqaruv/ ga kira olmasligi kerak"""
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(reverse('boshqaruv:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)
    
    def test_admin_can_access_dashboard(self):
        """Admin dashboardga kira olishi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.get(reverse('boshqaruv:dashboard'))
        self.assertEqual(response.status_code, 200)
    
    def test_superadmin_can_access_dashboard(self):
        """Superadmin dashboardga kira olishi kerak"""
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:dashboard'))
        self.assertEqual(response.status_code, 200)


class UserManagementTests(TestCase):
    """Test foydalanuvchilarni boshqarish"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin (Django superuser)
        self.superadmin = User.objects.create_user(
            username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin_user = User.objects.create_user(
            username='admin_user',
            password='testpass123',
            user_type='admin'
        )
        
        self.target_user = User.objects.create_user(
            username='target',
            password='testpass123',
            user_type='student'
        )
    
    def test_admin_can_view_user_list(self):
        """Admin user_list ni ko'ra olishi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_admin_can_edit_user(self):
        """Admin user_edit ga kira olishi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.get(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.target_user.id})
        )
        self.assertEqual(response.status_code, 200)
    
    def test_admin_cannot_make_admin(self):
        """Oddiy admin boshqa foydalanuvchini admin qila olmasligi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.target_user.id}),
            {
                'first_name': self.target_user.first_name or '',
                'last_name': self.target_user.last_name or '',
                'email': self.target_user.email or '',
                'phone_number': self.target_user.phone_number or '',
                'is_active': True,
                'user_type': 'admin'
            }
        )
        self.target_user.refresh_from_db()
        self.assertEqual(self.target_user.user_type, 'student')
        messages = list(response.wsgi_request._messages)
        self.assertTrue(
            any('huquqi yo\'q' in str(m) for m in messages)
        )
    
    def test_superadmin_can_make_admin(self):
        """Superadmin boshqa foydalanuvchini admin qila olishi kerak"""
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.target_user.id}),
            {
                'first_name': self.target_user.first_name or '',
                'last_name': self.target_user.last_name or '',
                'email': self.target_user.email or '',
                'phone_number': self.target_user.phone_number or '',
                'is_active': True,
                'user_type': 'admin'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.target_user.refresh_from_db()
        self.assertEqual(self.target_user.user_type, 'admin')
    
    def test_admin_can_change_to_student(self):
        """Admin student/teacher rolini o'zgartira olishi kerak"""
        self.target_user.user_type = 'teacher'
        self.target_user.save()
        
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.target_user.id}),
            {
                'first_name': self.target_user.first_name or '',
                'last_name': self.target_user.last_name or '',
                'email': self.target_user.email or '',
                'phone_number': self.target_user.phone_number or '',
                'is_active': True,
                'user_type': 'student'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.target_user.refresh_from_db()
        self.assertEqual(self.target_user.user_type, 'student')


class TeacherPermissionsTests(TestCase):
    """Test ustoz ruxsatlari"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin
        self.superadmin = User.objects.create_user(
            username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        self.teacher = User.objects.create_user(
            username='teacher',
            password='testpass123',
            user_type='teacher'
        )
    
    def test_admin_can_view_teacher_permissions(self):
        """Admin ustoz ruxsatlarini ko'ra olishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:teacher_permissions'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ruxsat Berish')
    
    def test_admin_can_grant_permission(self):
        """Admin ustozga ruxsat bera olishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:grant_permission'),
            {
                'teacher_id': self.teacher.id,
                'app_label': 'attestatsiya',
                'subject_name': 'General'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            TeacherSubjectPermission.objects.filter(
                teacher=self.teacher,
                app_label='attestatsiya'
            ).exists()
        )
    
    def test_admin_can_revoke_permission(self):
        """Admin ustoz ruxsatini bekor qila olishi kerak"""
        permission = TeacherSubjectPermission.objects.create(
            teacher=self.teacher,
            app_label='attestatsiya',
            subject='General'
        )
        
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:revoke_permission', kwargs={'permission_id': permission.id})
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            TeacherSubjectPermission.objects.filter(id=permission.id).exists()
        )


class FinanceTests(TestCase):
    """Test moliya monitoring"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin
        self.superadmin = User.objects.create_user(
            username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Wallet va Transaction yaratish
        # Avval mavjud wallet ni o'chirish (test izolyatsiyasi)
        Wallet.objects.filter(user=self.admin).delete()
        self.wallet = Wallet.objects.create(user=self.admin, balance=100000)
        Transaction.objects.create(
            wallet=self.wallet,
            amount=50000,
            transaction_type='deposit',
            description='Test deposit'
        )
    
    def test_admin_can_view_finance(self):
        """Admin moliya sahifasini ko'ra olishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Moliya')
        self.assertContains(response, 'Tranzaksiyalar')
    
    def test_finance_page_has_filters(self):
        """Moliya sahifasida filterlar bo'lishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sana')


class AdminManagementTests(TestCase):
    """Test adminlarni boshqarish"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin
        self.superadmin = User.objects.create_user(
            username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Student va Teacher (admin qilish uchun)
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            user_type='student'
        )
        
        self.teacher = User.objects.create_user(
            username='teacher',
            password='testpass123',
            user_type='teacher'
        )
    
    def test_admin_cannot_access_admin_management(self):
        """Oddiy admin Adminlar sahifasiga kira olMASLIGI kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:admin_management'))
        self.assertEqual(response.status_code, 302)
        # superuser_required decorator dashboard ga redirect qiladi
        self.assertIn('boshqaruv', response.url)
    
    def test_superuser_can_access_admin_management(self):
        """Superuser Adminlar sahifasiga kira olishi kerak"""
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:admin_management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Adminlar')
    
    def test_superuser_can_promote_to_admin(self):
        """Superuser student ni admin qila olishi kerak"""
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:promote_to_admin', kwargs={'user_id': self.student.id})
        )
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'admin')
        self.assertTrue(AdminProfile.objects.filter(user=self.student).exists())
    
    def test_superuser_can_demote_admin(self):
        """Superuser admin ni student ga qaytara olishi kerak"""
        # Avval admin qilamiz (get_or_create ishlatish)
        self.student.user_type = 'admin'
        self.student.save()
        AdminProfile.objects.get_or_create(user=self.student)
        
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:demote_admin', kwargs={'user_id': self.student.id})
        )
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'student')
        self.assertFalse(AdminProfile.objects.filter(user=self.student).exists())
    
    def test_superuser_cannot_demote_superuser(self):
        """Superuser superadmin ni tushira olMASLIGI kerak"""
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.post(
            reverse('boshqaruv:demote_admin', kwargs={'user_id': self.superadmin.id})
        )
        self.assertEqual(response.status_code, 302)
        self.superadmin.refresh_from_db()
        self.assertEqual(self.superadmin.user_type, 'admin')


class FinanceDepositWithdrawTests(TestCase):
    """Test finance module deposit and withdraw actions by unique_id"""
    
    def setUp(self):
        self.client = Client()
        
        # Finance user
        self.finance_user = User.objects.create_user(
            username='finance',
            password='testpass123',
            user_type='finance'
        )
        
        # Admin user
        self.admin_user = User.objects.create_user(
            username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Superuser
        self.superuser = User.objects.create_user(
            username='superuser',
            password='testpass123',
            user_type='admin'
        )
        self.superuser.is_superuser = True
        self.superuser.save()
        
        # Student user
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            user_type='student',
            unique_id='12345678'
        )
        self.student.wallet.balance = 1000
        self.student.wallet.save()
        
        # Teacher user
        self.teacher = User.objects.create_user(
            username='teacher',
            password='testpass123',
            user_type='teacher',
            unique_id='87654321'
        )
        self.teacher.wallet.balance = 50000
        self.teacher.wallet.save()
        
    def test_finance_access(self):
        """1. Finance user can access, student/teacher cannot"""
        # Student
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance_search'))
        self.assertEqual(response.status_code, 302)
        
        # Teacher
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance_search'))
        self.assertEqual(response.status_code, 302)
        
        # Finance
        self.client.login(username='finance', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance_search'))
        self.assertEqual(response.status_code, 200)

    def test_admin_superuser_finance_access(self):
        """2. Admin and superuser can access"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance_search'))
        self.assertEqual(response.status_code, 200)
        
        self.client.login(username='superuser', password='testpass123')
        response = self.client.get(reverse('boshqaruv:finance_search'))
        self.assertEqual(response.status_code, 200)

    def test_deposit_to_student_success(self):
        """3. Depositing to student succeeds"""
        self.client.login(username='finance', password='testpass123')
        initial_balance = self.student.wallet.balance
        amount = 15000
        
        response = self.client.post(
            reverse('boshqaruv:finance_deposit', kwargs={'user_id': self.student.id}),
            {'amount': str(amount), 'description': 'Oylik tolov'}
        )
        
        self.assertEqual(response.status_code, 302)
        self.student.wallet.refresh_from_db()
        self.assertEqual(self.student.wallet.balance, initial_balance + amount)
        
        tx = Transaction.objects.filter(wallet=self.student.wallet).last()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.transaction_type, 'deposit')
        self.assertEqual(tx.amount, amount)
        self.assertEqual(tx.sender, self.finance_user)

    def test_deposit_to_teacher_rejected(self):
        """4. Depositing to teacher target is rejected"""
        self.client.login(username='finance', password='testpass123')
        initial_balance = self.teacher.wallet.balance
        
        response = self.client.post(
            reverse('boshqaruv:finance_deposit', kwargs={'user_id': self.teacher.id}),
            {'amount': '5000', 'description': 'Xato'}
        )
        
        self.assertEqual(response.status_code, 302)
        self.teacher.wallet.refresh_from_db()
        self.assertEqual(self.teacher.wallet.balance, initial_balance)
        self.assertFalse(Transaction.objects.filter(wallet=self.teacher.wallet, transaction_type='deposit').exists())

    def test_withdraw_from_teacher_success(self):
        """5. Withdrawing from teacher succeeds when balance is sufficient"""
        self.client.login(username='finance', password='testpass123')
        initial_balance = self.teacher.wallet.balance
        amount = 20000
        
        response = self.client.post(
            reverse('boshqaruv:finance_withdraw', kwargs={'user_id': self.teacher.id}),
            {'amount': str(amount), 'description': 'Oylik maosh'}
        )
        
        self.assertEqual(response.status_code, 302)
        self.teacher.wallet.refresh_from_db()
        self.assertEqual(self.teacher.wallet.balance, initial_balance - amount)
        
        tx = Transaction.objects.filter(wallet=self.teacher.wallet).last()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.transaction_type, 'withdrawal')
        self.assertEqual(tx.amount, amount)
        self.assertEqual(tx.sender, self.finance_user)

    def test_withdraw_from_teacher_insufficient_balance(self):
        """6. Withdrawing from teacher target with insufficient balance is rejected"""
        self.client.login(username='finance', password='testpass123')
        initial_balance = self.teacher.wallet.balance
        amount = 100000  # More than 50000
        
        response = self.client.post(
            reverse('boshqaruv:finance_withdraw', kwargs={'user_id': self.teacher.id}),
            {'amount': str(amount), 'description': 'Kop pul'}
        )
        
        self.assertEqual(response.status_code, 302)
        self.teacher.wallet.refresh_from_db()
        self.assertEqual(self.teacher.wallet.balance, initial_balance)

    def test_withdraw_from_student_rejected(self):
        """7. Withdrawing from student target is rejected"""
        self.client.login(username='finance', password='testpass123')
        initial_balance = self.student.wallet.balance
        
        response = self.client.post(
            reverse('boshqaruv:finance_withdraw', kwargs={'user_id': self.student.id}),
            {'amount': '500', 'description': 'Studentdan olish'}
        )
        
        self.assertEqual(response.status_code, 302)
        self.student.wallet.refresh_from_db()
        self.assertEqual(self.student.wallet.balance, initial_balance)


from attestatsiya.models import AttestatsiyaTestResult

class AdditionalViewsTests(TestCase):
    """Test coverage for Purchases, Attempts, and Leaderboard views"""
    
    def setUp(self):
        self.client = Client()
        
        # Superuser
        self.superuser = User.objects.create_user(
            username='superuser',
            password='testpass123',
            user_type='admin'
        )
        self.superuser.is_superuser = True
        self.superuser.save()
        
        # Admin
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Student
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            user_type='student'
        )
        self.student.wallet.balance = 50000
        self.student.wallet.save()
        
        # Teacher
        self.teacher = User.objects.create_user(
            username='teacher',
            password='testpass123',
            user_type='teacher'
        )
        
        # Purchase Data
        self.transaction = Transaction.objects.create(
            wallet=self.student.wallet,
            amount=10000,
            transaction_type='purchase',
            description='Test sotib olindi'
        )
        
        # Test Data
        self.test = AttestatsiyaTest.objects.create(
            title='Sample Test',
            author=self.teacher,
            description='Sample description',
            price=0
        )
        
        # Attempts Data
        self.attempt1 = AttestatsiyaTestAttempt.objects.create(
            student=self.student,
            test=self.test,
            score=30,
            is_passed=True
        )
        from django.utils import timezone
        self.attempt1.completed_at = timezone.now()
        self.attempt1.save()
        AttestatsiyaTestResult.objects.create(
            attempt=self.attempt1,
            total_questions=50,
            correct_count=30,
            incorrect_count=20,
            unanswered_count=0,
            percentage=60.0
        )
        
        # Student 2 for leaderboard sorting check
        self.student2 = User.objects.create_user(
            username='student2',
            password='testpass123',
            user_type='student'
        )
        self.student2.wallet.save() # Ensure wallet exists
        
        self.attempt2 = AttestatsiyaTestAttempt.objects.create(
            student=self.student2,
            test=self.test,
            score=45,
            is_passed=True
        )
        self.attempt2.completed_at = timezone.now()
        self.attempt2.save()
        AttestatsiyaTestResult.objects.create(
            attempt=self.attempt2,
            total_questions=50,
            correct_count=45,
            incorrect_count=5,
            unanswered_count=0,
            percentage=90.0
        )

    def test_purchases_access_and_data(self):
        # Unauthenticated / Student
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:purchases'))
        self.assertEqual(response.status_code, 302)
        
        # Admin
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:purchases'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.transaction, response.context['page_obj'].object_list)
        
    def test_attempts_access_and_data(self):
        # Unauthenticated / Student
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:attempts'))
        self.assertEqual(response.status_code, 302)
        
        # Admin
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:attempts'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.attempt1, response.context['page_obj'].object_list)

    def test_leaderboard_access_and_order(self):
        # Unauthenticated / Student
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:test_leaderboard', kwargs={'test_id': self.test.id}))
        self.assertEqual(response.status_code, 302)
        
        # Admin
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:test_leaderboard', kwargs={'test_id': self.test.id}))
        self.assertEqual(response.status_code, 200)
        
        # Check sorting by score descending
        leaderboard = list(response.context['leaderboard'])
        self.assertEqual(leaderboard[0], self.attempt2)  # Score 45
        self.assertEqual(leaderboard[1], self.attempt1)  # Score 30
