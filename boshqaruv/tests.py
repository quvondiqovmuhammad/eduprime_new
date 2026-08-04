from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from users.models import AdminProfile, Wallet, Transaction
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt

import json

User = get_user_model()


class BoshqaruvAccessTests(TestCase):
    """Test boshqaruv paneliga kirish huquqlari"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin yaratish (Django superuser)
        self.superadmin = User.objects.create_user(
            email='superadmin@example.com', username='superadmin',
            password='testpass123',
            user_type='admin'  # user_type admin bo'lsa ham is_superuser=True bo'lsa superadmin hisoblanadi
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Admin (user_type='admin')
        self.admin_user = User.objects.create_user(
            email='admin_user@example.com', username='admin_user',
            password='testpass123',
            user_type='admin'
        )
        
        # Student
        self.student = User.objects.create_user(
            email='student@example.com', username='student',
            password='testpass123',
            user_type='student'
        )
        
        # Teacher
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher',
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
            email='superadmin@example.com', username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin_user = User.objects.create_user(
            email='admin_user@example.com', username='admin_user',
            password='testpass123',
            user_type='admin'
        )
        
        self.target_user = User.objects.create_user(
            email='target@example.com', username='target',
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

    def test_admin_cannot_access_admin_list(self):
        """Oddiy admin ?type=admin ga kira olmasligi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_list') + '?type=admin')
        self.assertEqual(response.status_code, 302)
        messages = list(response.wsgi_request._messages)
        self.assertTrue(
            any('ko\'rish huquqingiz yo\'q' in str(m) for m in messages)
        )

    def test_admin_general_list_excludes_admins(self):
        """Oddiy adminning umumiy ro'yxatida adminlar va superadminlar ko'rinmasligi kerak"""
        self.client.login(username='admin_user', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_list'))
        self.assertEqual(response.status_code, 200)
        
        users_in_context = response.context['page_obj'].object_list
        # Should contain target_user (student)
        self.assertIn(self.target_user, users_in_context)
        # Should NOT contain admin_user or superadmin
        self.assertNotIn(self.admin_user, users_in_context)
        self.assertNotIn(self.superadmin, users_in_context)


class TeacherPermissionsTests(TestCase):
    """Test ustoz ruxsatlari"""
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin
        self.superadmin = User.objects.create_user(
            email='superadmin@example.com', username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            email='admin@example.com', username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher',
            user_type='teacher'
        )
    
    def test_admin_can_view_teacher_permissions(self):
        """Eski ruxsatlar sahifasi endi redirect qilishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:teacher_permissions'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('boshqaruv:user_list'))
        
    def test_merged_teacher_permissions_in_user_edit(self):
        """User edit formasi orqali Ustoz roli va fanini birdaniga saqlash testi"""
        self.client.login(username='superadmin', password='testpass123')
        
        # Oddiy foydalanuvchini Ustoz qilish va IELTS + DTM ni belgilash
        from users.models import CustomUser
        student = CustomUser.objects.create_user(
            username='test_student',
            password='password',
            first_name='Test',
            last_name='Student',
            email='test_student@example.com',
            user_type='student'
        )
        
        post_data = {
            'first_name': 'Test',
            'last_name': 'Teacher',
            'email': 'test@example.com',
            'phone_number': '+998901234567',
            'user_type': 'teacher',
            'is_active': 'on',
            'teacher_subject': 'Matematika'
        }
        
        response = self.client.post(reverse('boshqaruv:user_edit', args=[student.id]), post_data)
        self.assertEqual(response.status_code, 302)
        
        student.refresh_from_db()
        self.assertEqual(student.user_type, 'teacher')
        
        self.assertTrue(hasattr(student, 'teacher_profile'))
        self.assertEqual(student.teacher_profile.subject, 'Matematika')
        
        # GET request orqali oldingi tanlovlar pre-check qilinganini tekshirish
        response = self.client.get(reverse('boshqaruv:user_edit', args=[student.id]))
        self.assertEqual(response.context['current_subject'], 'Matematika')

    def test_exam_analytics_access(self):
        """Phase B: Exam analytics faqat admin va superadminlarga ruxsat etilgan bo'lishi kerak"""
        # Teacher access denid
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(reverse('boshqaruv:exam_analytics', args=['ielts']))
        self.assertEqual(response.status_code, 302) # Redirect to login/dashboard due to admin_required
        
        # Student access denid
        from users.models import CustomUser
        student = CustomUser.objects.create_user(username='stu1', email='stu1@example.com', password='p', user_type='student')
        self.client.login(username='stu1', password='p')
        response = self.client.get(reverse('boshqaruv:exam_analytics', args=['ielts']))
        self.assertEqual(response.status_code, 302)
        
        # Admin access ok
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:exam_analytics', args=['ielts']))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'boshqaruv/exam_analytics.html')
        self.assertContains(response, 'IELTS Statistikasi')
        
        response = self.client.get(reverse('boshqaruv:exam_analytics', args=['dtm']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'DTM Statistikasi')
        
        # 404 for invalid app
        response = self.client.get(reverse('boshqaruv:exam_analytics', args=['invalid_app']))
        self.assertEqual(response.status_code, 404)

    def test_exam_chart_data(self):
        """Phase B: Chart data endpoint JSON qaytarishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:exam_chart_data', args=['attestatsiya']))
        self.assertEqual(response.status_code, 200)
        
        import json
        data = json.loads(response.content)
        self.assertIn('labels', data)
        self.assertIn('counts', data)


class FinanceTests(TestCase):
    
    def setUp(self):
        self.client = Client()
        
        # Superadmin
        self.superadmin = User.objects.create_user(
            email='superadmin@example.com', username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            email='admin@example.com', username='admin',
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
            email='superadmin@example.com', username='superadmin',
            password='testpass123',
            user_type='admin'
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()
        
        # Oddiy admin
        self.admin = User.objects.create_user(
            email='admin@example.com', username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Student va Teacher (admin qilish uchun)
        self.student = User.objects.create_user(
            email='student@example.com', username='student',
            password='testpass123',
            user_type='student'
        )
        
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher',
            password='testpass123',
            user_type='teacher'
        )
    
    def test_admin_can_access_admin_management(self):
        """Oddiy admin Adminlar sahifasiga kira olishi kerak"""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:admin_management'))
        self.assertEqual(response.status_code, 200)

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
            email='finance@example.com', username='finance',
            password='testpass123',
            user_type='finance'
        )
        
        # Admin user
        self.admin_user = User.objects.create_user(
            email='admin@example.com', username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Superuser
        self.superuser = User.objects.create_user(
            email='superuser@example.com', username='superuser',
            password='testpass123',
            user_type='admin'
        )
        self.superuser.is_superuser = True
        self.superuser.save()
        
        # Student user
        self.student = User.objects.create_user(
            email='student@example.com', username='student',
            password='testpass123',
            user_type='student',
            unique_id='12345678'
        )
        self.student.wallet.balance = 1000
        self.student.wallet.save()
        
        # Teacher user
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher',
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
            email='superuser@example.com', username='superuser',
            password='testpass123',
            user_type='admin'
        )
        self.superuser.is_superuser = True
        self.superuser.save()
        
        # Admin
        self.admin = User.objects.create_user(
            email='admin@example.com', username='admin',
            password='testpass123',
            user_type='admin'
        )
        
        # Student
        self.student = User.objects.create_user(
            email='student@example.com', username='student',
            password='testpass123',
            user_type='student'
        )
        self.student.wallet.balance = 50000
        self.student.wallet.save()
        
        # Teacher
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher',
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
            email='student2@example.com', username='student2',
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
        
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:test_leaderboard', kwargs={'test_id': self.test.id}))
        self.assertEqual(response.status_code, 200)
        
        # Check sorting by score descending
        leaderboard = list(response.context['leaderboard'])
        self.assertEqual(leaderboard[0], self.attempt2)  # Score 45
        self.assertEqual(leaderboard[1], self.attempt1)  # Score 30

class UserDetailViewTests(TestCase):
    def setUp(self):
        self.superadmin = User.objects.create_superuser(
            email='superadmin@example.com', username='superadmin', password='testpass123'
        )
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher', password='testpass123', user_type='teacher'
        )
        self.student = User.objects.create_user(
            email='student@example.com', username='student', password='testpass123', user_type='student'
        )
        
        # Student Test Attempt
        self.test = AttestatsiyaTest.objects.create(
            title="Sample Test",
            author=self.teacher,
            status='active',
            price=0
        )
        self.attempt = AttestatsiyaTestAttempt.objects.create(
            student=self.student,
            test=self.test,
            score=90,
            is_passed=True
        )
        from django.utils import timezone
        self.attempt.completed_at = timezone.now()
        self.attempt.save()

    def test_access_permissions(self):
        # Unauthenticated
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': self.student.id}))
        self.assertEqual(response.status_code, 302)
        
        # Student
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': self.student.id}))
        self.assertEqual(response.status_code, 302)
        
        # Admin
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': self.student.id}))
        self.assertEqual(response.status_code, 200)

    def test_student_detail_data(self):
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': self.student.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['target_user'], self.student)
        self.assertTrue(len(response.context['attempts']) > 0)
        self.assertEqual(response.context['attempts'][0]['title'], 'Sample Test')

    def test_teacher_detail_data(self):
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': self.teacher.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['target_user'], self.teacher)
        self.assertTrue(len(response.context['tests_created']) > 0)
        self.assertEqual(response.context['tests_created'][0]['title'], 'Sample Test')

    def test_404_nonexistent_user(self):
        self.client.login(username='superadmin', password='testpass123')
        response = self.client.get(reverse('boshqaruv:user_detail', kwargs={'user_id': 9999}))
        self.assertEqual(response.status_code, 404)


class TahrirlashLinkHrefTests(TestCase):
    """
    Regression tests for the Tahrirlash (Edit) and O'chirish (Delete) button hrefs.

    Root cause of original bug:
      base.html sets `hx-boost="true"` on <body>, enabling HTMX globally.
      When users clicked "Tahrirlash" in the admin panel (which extends base.html),
      HTMX intercepted the click and performed an AJAX body-swap instead of a real
      page navigation. The target URL was correct but HTMX swapped in the wrong
      page content — so the user saw a completely unrelated page.

    Fix applied:
      `base_panel.html` wraps its {% block body %} content in
      `<div hx-boost="false">` which cancels HTMX boosting for all admin links.

    These tests assert:
      1. The rendered href of each Tahrirlash/O'chirish link matches the expected
         namespaced URL exactly (list page AND detail page).
      2. The rendered admin page HTML contains `hx-boost="false"` to confirm the
         HTMX fix is in place.
    """

    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_user(
            email='superadmin@example.com',
            username='superadmin',
            password='testpass123',
            user_type='admin',
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()

        self.target_student = User.objects.create_user(
            email='target@example.com',
            username='target_student',
            password='testpass123',
            user_type='student',
        )

        self.expected_edit_url = reverse(
            'boshqaruv:user_edit', kwargs={'user_id': self.target_student.pk}
        )
        self.expected_delete_url = reverse(
            'boshqaruv:user_delete', kwargs={'user_id': self.target_student.pk}
        )

    # ── Detail page ───────────────────────────────────────────────────────────

    def test_user_detail_tahrirlash_href_is_correct(self):
        """user_detail.html: Tahrirlash link must resolve to the edit-user URL."""
        self.client.force_login(self.superadmin)
        response = self.client.get(
            reverse('boshqaruv:user_detail', kwargs={'user_id': self.target_student.pk})
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn(
            f'href="{self.expected_edit_url}"',
            content,
            msg=(
                f"Expected Tahrirlash link href='{self.expected_edit_url}' "
                f"not found in user_detail page."
            ),
        )

    def test_user_detail_ochirish_href_is_correct(self):
        """user_detail.html: O'chirish link must resolve to the delete-user URL."""
        self.client.force_login(self.superadmin)
        response = self.client.get(
            reverse('boshqaruv:user_detail', kwargs={'user_id': self.target_student.pk})
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn(
            f'href="{self.expected_delete_url}"',
            content,
            msg=(
                f"Expected O'chirish link href='{self.expected_delete_url}' "
                f"not found in user_detail page."
            ),
        )

    # ── HTMX boost-disable fix ────────────────────────────────────────────────

    def test_admin_panel_disables_htmx_boost(self):
        """
        The admin panel must render hx-boost="false" to cancel the global
        hx-boost="true" inherited from base.html.  Without this, HTMX
        intercepts every link click and navigates to the wrong page.
        """
        self.client.force_login(self.superadmin)
        response = self.client.get(reverse('boshqaruv:user_list'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn(
            'hx-boost="false"',
            content,
            msg=(
                'hx-boost="false" not found in admin panel HTML. '
                'HTMX boosting is still active and will intercept link clicks, '
                'causing navigation to the wrong page.'
            ),
        )


class UserEditFormTests(TestCase):
    """
    Regression + feature tests for the user_edit view and form.

    Root cause of the 'redirects to user list instead of edit form' bug:
      The POST handler called redirect('boshqaruv:user_list') on success
      instead of redirect('boshqaruv:user_detail', user_id=...).
      The GET path was fine — it always rendered the edit form correctly.

    Fixes applied:
      1. Successful POST now redirects to boshqaruv:user_detail.
      2. Email uniqueness is validated before save; a collision shows a clear
         error message and re-renders the form (no IntegrityError crash).
      3. Cancel button in the template goes to user_detail, not user_list.
    """

    def setUp(self):
        self.client = Client()

        self.superadmin = User.objects.create_user(
            email='superadmin@example.com',
            username='superadmin',
            password='testpass123',
            user_type='admin',
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()

        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            username='admin_user',
            password='testpass123',
            user_type='admin',
        )

        self.student = User.objects.create_user(
            email='student@example.com',
            username='student',
            password='testpass123',
            user_type='student',
        )

        self.other_user = User.objects.create_user(
            email='other@example.com',
            username='other_user',
            password='testpass123',
            user_type='student',
        )

        self.edit_url = reverse('boshqaruv:user_edit', kwargs={'user_id': self.student.pk})
        self.detail_url = reverse('boshqaruv:user_detail', kwargs={'user_id': self.student.pk})

    def _post_edit(self, user_type='student', email=None, first_name='Test',
                   last_name='User', phone_number='', is_active=True, teacher_subject=None):
        """Helper: POST to the edit form with sensible defaults."""
        data = {
            'first_name': first_name,
            'last_name': last_name,
            'email': email or self.student.email,
            'phone_number': phone_number,
            'user_type': user_type,
        }
        if is_active:
            data['is_active'] = 'on'
        if user_type == 'teacher':
            data['teacher_subject'] = teacher_subject or 'Matematika'
        return self.client.post(self.edit_url, data)

    # ── Test 1: GET renders form pre-filled ──────────────────────────────────

    def test_get_edit_page_renders_prefilled_form(self):
        """GET /tahrirlash/ renders the edit form with the user's current values."""
        self.client.force_login(self.superadmin)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()

        # Username shown (readonly)
        self.assertIn(self.student.username, content)
        # Current email pre-filled
        self.assertIn(self.student.email, content)
        # Page title
        self.assertIn('Tahrirlash', content)
        # Context variable present
        self.assertEqual(response.context['target_user'], self.student)

    # ── Test 2: POST role change → DB updated, redirect to detail page ───────

    def test_post_role_change_updates_db_and_redirects_to_detail(self):
        """POST student→teacher: user_type updated in DB, redirect to user_detail."""
        self.client.force_login(self.superadmin)
        response = self._post_edit(user_type='teacher')

        # Must redirect to user_detail (not user_list)
        self.assertRedirects(response, self.detail_url, fetch_redirect_response=False)

        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'teacher')

    def test_post_role_change_to_finance_updates_db(self):
        """POST student→finance: user_type updated in DB by superadmin."""
        self.client.force_login(self.superadmin)
        response = self._post_edit(user_type='finance')
        self.assertRedirects(response, self.detail_url, fetch_redirect_response=False)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'finance')

    def test_detail_page_reflects_new_role_after_edit(self):
        """After a role change, the user_detail page shows the updated role."""
        self.client.force_login(self.superadmin)
        self._post_edit(user_type='teacher')

        # Follow redirect to detail page
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        # The updated user_type should be in context
        self.assertEqual(response.context['target_user'].user_type, 'teacher')

    # ── Test 3: Email collision → validation error, no crash ─────────────────

    def test_post_duplicate_email_shows_error_does_not_save(self):
        """POST with an email already used by another user: error shown, no save, no crash."""
        self.client.force_login(self.superadmin)
        original_email = self.student.email

        response = self._post_edit(email=self.other_user.email)

        # Must re-render the form (200), not redirect
        self.assertEqual(response.status_code, 200)

        # Error message in the response
        content = response.content.decode()
        self.assertIn(self.other_user.email, content)
        self.assertIn('allaqachon', content)  # Uzbek "already" from our error msg

        # Email must not have changed in the DB
        self.student.refresh_from_db()
        self.assertEqual(self.student.email, original_email)

    def test_post_same_email_allowed(self):
        """POST keeping the same email (no change) must not trigger a uniqueness error."""
        self.client.force_login(self.superadmin)
        response = self._post_edit(email=self.student.email, user_type='teacher')
        # Should redirect successfully, not show an error
        self.assertRedirects(response, self.detail_url, fetch_redirect_response=False)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'teacher')

    # ── Test 4: Non-admin cannot access the edit URL ─────────────────────────

    def test_unauthenticated_cannot_access_edit(self):
        """Unauthenticated request is redirected to the login page."""
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 302)
        # The redirect must go to the login page (not the edit page itself)
        self.assertIn('/login/', response.url)

    def test_student_cannot_access_edit(self):
        """A student user cannot access another user's edit page."""
        self.client.force_login(self.student)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 302)

    def test_regular_admin_can_access_edit(self):
        """A regular admin (non-superuser) can access the edit page."""
        self.client.force_login(self.admin_user)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)

    def test_regular_admin_cannot_assign_admin_role(self):
        """A regular admin cannot promote a user to admin role."""
        self.client.force_login(self.admin_user)
        response = self._post_edit(user_type='admin')
        # View redirects back to edit page with error — no DB change
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'student')

    # ── Test 5: dashboard_dispatcher routes correctly after role change ───────

    def test_dashboard_dispatcher_routes_teacher_after_role_change(self):
        """
        After changing a student→teacher via the edit form, that user's
        next login is routed to the teacher dashboard by dashboard_dispatcher.
        Closes the loop between user_edit and the role-routing fix.
        """
        # Step 1: superadmin changes student → teacher
        self.client.force_login(self.superadmin)
        self._post_edit(user_type='teacher')
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'teacher')

        # Step 2: student logs in and hits dashboard_dispatcher
        self.client.force_login(self.student)
        response = self.client.get(reverse('users:dashboard_dispatcher'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('teacher', response.url)

    def test_dashboard_dispatcher_routes_finance_after_role_change(self):
        """After student→finance via edit form, dispatcher routes to finance panel."""
        self.client.force_login(self.superadmin)
        self._post_edit(user_type='finance')
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'finance')

        self.client.force_login(self.student)
        response = self.client.get(reverse('users:dashboard_dispatcher'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('moliya', response.url)

    def test_dashboard_dispatcher_routes_admin_after_role_change(self):
        """After student→admin via edit form, dispatcher routes to boshqaruv dashboard."""
        self.client.force_login(self.superadmin)
        self._post_edit(user_type='admin')
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'admin')

        self.client.force_login(self.student)
        response = self.client.get(reverse('users:dashboard_dispatcher'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('boshqaruv', response.url)


class MessageAccumulationTests(TestCase):
    """
    Regression tests for the duplicate/accumulated message bug.

    Root cause:
      base_panel.html overrides {% block body %} from base.html, which
      means the {% block messages %} inside base.html's body was never
      rendered in the admin panel.  Django only clears messages from the
      session when they are iterated in a template.  Since no admin page
      iterated them, every redirect that called messages.error() added
      another copy to the session.  After N attempts, the next page that
      DID render messages showed N copies at once.

    Fix:
      base_panel.html now renders {% for message in messages %} directly
      in the main-content area (above {% block content %}), so messages
      are consumed on every admin page.
    """

    def setUp(self):
        self.client = Client()

        self.superadmin = User.objects.create_user(
            email='super@example.com',
            username='superadmin',
            password='testpass123',
            user_type='admin',
        )
        self.superadmin.is_superuser = True
        self.superadmin.save()

        self.other_user = User.objects.create_user(
            email='other@example.com',
            username='other_user',
            password='testpass123',
            user_type='student',
        )

    # ── Self-edit: exactly ONE message per attempt ────────────────────────────

    def test_self_edit_single_redirect_has_one_message(self):
        """
        A single self-edit attempt → 302 to user_list.
        The redirect target must show exactly ONE error message, not multiples.
        """
        self.client.force_login(self.superadmin)
        self_edit_url = reverse(
            'boshqaruv:user_edit', kwargs={'user_id': self.superadmin.pk}
        )

        response = self.client.get(self_edit_url)
        self.assertEqual(response.status_code, 302)

        follow_response = self.client.get(response.url)
        self.assertEqual(follow_response.status_code, 200)

        content = follow_response.content.decode()
        occurrences = content.count("tahrirlay olmaysiz")
        self.assertEqual(
            occurrences, 1,
            msg=f"Expected error message exactly 1 time, found {occurrences} times."
        )

    def test_self_edit_five_times_no_accumulation(self):
        """
        Simulates the reported bug: superadmin hits self-edit 5 times,
        each time following the redirect (which now consumes the message).
        After 5 round-trips, no stale messages should remain on the next page.
        """
        self.client.force_login(self.superadmin)
        self_edit_url = reverse(
            'boshqaruv:user_edit', kwargs={'user_id': self.superadmin.pk}
        )

        for _ in range(5):
            r = self.client.get(self_edit_url)
            self.assertEqual(r.status_code, 302)
            self.client.get(r.url)  # follow redirect → messages consumed here

        # Final page: no accumulated messages remain
        response = self.client.get(reverse('boshqaruv:user_list'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()

        occurrences = content.count("tahrirlay olmaysiz")
        self.assertEqual(
            occurrences, 0,
            msg=f"After 5 self-edit round-trips, expected 0 stale messages "
                f"on next page load, found {occurrences}. "
                f"Messages are still accumulating in the session."
        )

    # ── Admin panel pages render (and consume) messages ───────────────────────

    def test_admin_list_page_renders_messages_block(self):
        """user_list page must contain admin-messages container when messages exist."""
        self.client.force_login(self.superadmin)

        self.client.get(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.superadmin.pk})
        )

        response = self.client.get(reverse('boshqaruv:user_list'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('admin-messages', content,
            msg="admin-messages container not found — messages not rendered on "
                "admin pages, so they accumulate in the session.")

    def test_messages_cleared_after_render(self):
        """After messages are rendered once, they must not appear on the next page."""
        self.client.force_login(self.superadmin)

        self.client.get(
            reverse('boshqaruv:user_edit', kwargs={'user_id': self.superadmin.pk})
        )

        # First render — consumes the message
        self.client.get(reverse('boshqaruv:user_list'))

        # Second render — must be empty
        response2 = self.client.get(reverse('boshqaruv:user_list'))
        content2 = response2.content.decode()
        self.assertNotIn('tahrirlay olmaysiz', content2,
            msg="Error message appeared on a second page load — not cleared "
                "after first render (still accumulating in session).")

class RoleBadgeTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='test_super',
            email='super@example.com',
            password='testpass123'
        )
        
    def test_superadmin_badge_on_user_detail(self):
        """
        Verify that a superuser displays the 'Superadmin' role badge
        on the user detail page.
        """
        self.client.force_login(self.superadmin)
        url = reverse('boshqaruv:user_detail', kwargs={'user_id': self.superadmin.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Superadmin')

    def test_superadmin_badge_on_user_list(self):
        """
        Verify that a superuser displays the 'Superadmin' role badge
        on the user list page.
        """
        self.client.force_login(self.superadmin)
        url = reverse('boshqaruv:user_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Superadmin')

class AdminRoleRestrictionsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='super', email='super@example.com', password='testpass123'
        )
        self.admin_user = User.objects.create_user(
            username='admin_role', email='admin@example.com', password='testpass123', user_type='admin'
        )
        self.student = User.objects.create_user(
            username='student1', email='student@example.com', password='testpass123', user_type='student'
        )
        self.finance = User.objects.create_user(
            username='finance1', email='finance@example.com', password='testpass123', user_type='finance'
        )

    def test_admin_access_allowed(self):
        self.client.force_login(self.admin_user)
        urls = [
            reverse('boshqaruv:dashboard'),
            reverse('boshqaruv:user_list'),
            reverse('boshqaruv:user_detail', args=[self.student.id]),
            reverse('boshqaruv:finance'),
            reverse('boshqaruv:admin_management')
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)

    def test_admin_cannot_assign_admin_role(self):
        self.client.force_login(self.admin_user)
        url = reverse('boshqaruv:user_edit', args=[self.student.id])
        response = self.client.post(url, {
            'first_name': 'Test',
            'last_name': 'Test',
            'email': 'student@example.com',
            'phone_number': '123456789',
            'user_type': 'admin'
        })
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_type, 'student')

    def test_admin_cannot_delete_superuser_or_admin(self):
        self.client.force_login(self.admin_user)
        # Cannot delete superadmin
        url1 = reverse('boshqaruv:user_delete', args=[self.superadmin.id])
        response1 = self.client.post(url1)
        self.assertTrue(User.objects.filter(id=self.superadmin.id).exists())
        
        # Cannot delete another admin
        other_admin = User.objects.create_user(
            username='admin2', email='admin2@example.com', password='testpass123', user_type='admin'
        )
        url2 = reverse('boshqaruv:user_delete', args=[other_admin.id])
        response2 = self.client.post(url2)
        self.assertTrue(User.objects.filter(id=other_admin.id).exists())

    def test_admin_cannot_finance_deposit(self):
        self.client.force_login(self.admin_user)
        url = reverse('boshqaruv:finance_deposit', args=[self.student.id])
        response = self.client.post(url, {'amount': '1000'})
        self.assertEqual(response.status_code, 302)
        # Check messages for error (blocked)
        messages_list = list(response.wsgi_request._messages)
        self.assertTrue(any("moliya operatsiyalari taqiqlangan" in str(m) for m in messages_list))

    def test_finance_can_deposit(self):
        self.client.force_login(self.finance)
        Wallet.objects.get_or_create(user=self.student)
        url = reverse('boshqaruv:finance_deposit', args=[self.student.id])
        response = self.client.post(url, {'amount': '1000', 'description': 'test'})
        wallet = Wallet.objects.get(user=self.student)
        self.assertEqual(wallet.balance, 1000)


class ExamTeachersTests(TestCase):
    def setUp(self):
        self.superadmin = User.objects.create_superuser(
            username='superadmin', email='super@example.com', password='123'
        )
        self.teacher_with_subject = User.objects.create_user(
            username='t_with', email='with@example.com', password='123', user_type='teacher'
        )
        from users.models import TeacherProfile
        TeacherProfile.objects.create(user=self.teacher_with_subject, subject='Matematika')

        self.teacher_without_subject = User.objects.create_user(
            username='t_without', email='without@example.com', password='123', user_type='teacher'
        )
        TeacherProfile.objects.create(user=self.teacher_without_subject, subject='')

    def test_exam_teachers_empty_by_default(self):
        """Newly-made teacher (role + subject set, no explicit attachment) shouldn't appear on lists"""
        self.client.login(username='superadmin', password='123')
        # Check Attestatsiya
        resp = self.client.get(reverse('boshqaruv:exam_teachers', args=['attestatsiya']))
        self.assertNotIn(self.teacher_with_subject, resp.context['teachers'])
        self.assertIn(self.teacher_with_subject, resp.context['unassigned_teachers'])
        # Check DTM
        resp = self.client.get(reverse('boshqaruv:exam_teachers', args=['dtm']))
        self.assertNotIn(self.teacher_with_subject, resp.context['teachers'])
        
        # Check Test Ruxsatlari card
        resp = self.client.get(reverse('boshqaruv:user_detail', args=[self.teacher_with_subject.id]))
        # The card shouldn't show any 'qualified' exam
        test_ruxsatlari = resp.context['test_ruxsatlari']
        self.assertEqual(len(test_ruxsatlari), 0)

    def test_attach_and_remove_exam_teacher(self):
        """Explicit attach/remove flows"""
        self.client.login(username='superadmin', password='123')
        # Attach to attestatsiya
        response = self.client.post(
            reverse('boshqaruv:attach_exam_teacher', args=['attestatsiya']),
            {'user_id': self.teacher_with_subject.id}
        )
        self.assertEqual(response.status_code, 302)
        
        # Verify they are now in the list and card
        resp = self.client.get(reverse('boshqaruv:exam_teachers', args=['attestatsiya']))
        self.assertIn(self.teacher_with_subject, resp.context['teachers'])
        
        resp = self.client.get(reverse('boshqaruv:user_detail', args=[self.teacher_with_subject.id]))
        self.assertEqual(len(resp.context['test_ruxsatlari']), 1)
        self.assertEqual(resp.context['test_ruxsatlari'][0]['code'], 'attestatsiya')
        
        # Also attach to DTM to test multi
        self.client.post(reverse('boshqaruv:attach_exam_teacher', args=['dtm']), {'user_id': self.teacher_with_subject.id})
        
        # Remove from attestatsiya
        resp = self.client.post(
            reverse('boshqaruv:remove_exam_teacher', args=['attestatsiya', self.teacher_with_subject.id])
        )
        self.assertEqual(resp.status_code, 302)
        
        # Verify removed from attestatsiya but DTM remains
        resp = self.client.get(reverse('boshqaruv:exam_teachers', args=['attestatsiya']))
        self.assertNotIn(self.teacher_with_subject, resp.context['teachers'])
        
        resp = self.client.get(reverse('boshqaruv:exam_teachers', args=['dtm']))
        self.assertIn(self.teacher_with_subject, resp.context['teachers'])
        
        # Card should now have 1 (DTM)
        resp = self.client.get(reverse('boshqaruv:user_detail', args=[self.teacher_with_subject.id]))
        self.assertEqual(len(resp.context['test_ruxsatlari']), 1)
        self.assertEqual(resp.context['test_ruxsatlari'][0]['code'], 'dtm')

    def test_ielts_and_sat_eligibility(self):
        """IELTS and SAT should filter the unassigned teachers list by specific subjects"""
        self.client.login(username='superadmin', password='123')
        
        from users.models import TeacherProfile
        
        # Create an English teacher
        t_english = User.objects.create_user(username='t_eng', email='eng@ex.com', password='123', user_type='teacher')
        TeacherProfile.objects.create(user=t_english, subject='Ingliz tili')
        
        # Create a Math teacher
        t_math = User.objects.create_user(username='t_math', email='math@ex.com', password='123', user_type='teacher')
        TeacherProfile.objects.create(user=t_math, subject='Matematika')
        
        # Check IELTS list (only English teacher)
        resp_ielts = self.client.get(reverse('boshqaruv:exam_teachers', args=['ielts']))
        unassigned_ielts = resp_ielts.context['unassigned_teachers']
        self.assertIn(t_english, unassigned_ielts)
        self.assertNotIn(t_math, unassigned_ielts)
        self.assertNotIn(self.teacher_with_subject, unassigned_ielts) # has 'Matematika'
        
        # Check SAT list (English and Math teachers)
        resp_sat = self.client.get(reverse('boshqaruv:exam_teachers', args=['sat']))
        unassigned_sat = resp_sat.context['unassigned_teachers']
        self.assertIn(t_english, unassigned_sat)
        self.assertIn(t_math, unassigned_sat)
        self.assertIn(self.teacher_with_subject, unassigned_sat) # has 'Matematika'
        
        # Create a Physics teacher and verify they are excluded from both
        t_physics = User.objects.create_user(username='t_phys', email='phys@ex.com', password='123', user_type='teacher')
        TeacherProfile.objects.create(user=t_physics, subject='Fizika')
        
        resp_ielts = self.client.get(reverse('boshqaruv:exam_teachers', args=['ielts']))
        self.assertNotIn(t_physics, resp_ielts.context['unassigned_teachers'])
        
        resp_sat = self.client.get(reverse('boshqaruv:exam_teachers', args=['sat']))
        self.assertNotIn(t_physics, resp_sat.context['unassigned_teachers'])

        # Attestatsiya should include all 3
        resp_att = self.client.get(reverse('boshqaruv:exam_teachers', args=['attestatsiya']))
        self.assertIn(t_english, resp_att.context['unassigned_teachers'])
        self.assertIn(t_math, resp_att.context['unassigned_teachers'])
        self.assertIn(t_physics, resp_att.context['unassigned_teachers'])

    def test_remove_requires_admin(self):
        """Remove action requires admin permission"""
        # A student should not be able to remove an attachment
        self.client.login(username='student_user', password='123')
        resp = self.client.post(
            reverse('boshqaruv:remove_exam_teacher', args=['attestatsiya', self.teacher_with_subject.id])
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('users:login'), resp.url)
