from django.utils import timezone
from users.models import Transaction
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt

# Import test models with error handling
try:
    from dtm.models import DTMTest, DTMTestAttempt
except ImportError:
    DTMTest = None
    DTMTestAttempt = None

try:
    from ielts.models import IELTSTest, IELTSTestAttempt
except ImportError:
    IELTSTest = None
    IELTSTestAttempt = None

try:
    from sat.models import SATTest, SATTestAttempt
except ImportError:
    SATTest = None
    SATTestAttempt = None

try:
    from milliy.models import MilliyTest, MilliyTestAttempt
except ImportError:
    MilliyTest = None
    MilliyTestAttempt = None

try:
    from umumiy.models import UmumiyTest, UmumiyTestAttempt
except ImportError:
    UmumiyTest = None
    UmumiyTestAttempt = None

try:
    from full_test.models import FullTest, FullTestAttempt
except ImportError:
    FullTest = None
    FullTestAttempt = None


def get_user_profile_data(target_user):
    """
    Given a user, fetches their aggregated data for profiles (attempts, tests created, wallet info).
    Returns a dictionary to be merged into the template context.
    """
    context = {}
    
    # Umumiy hamyon ma'lumotlari (barcha rollar uchun, agar mavjud bo'lsa)
    wallet = getattr(target_user, 'wallet', None)
    context['wallet'] = wallet
    
    if target_user.user_type == 'student':
        # Tranzaksiyalar
        transactions = []
        if wallet:
            transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')
        context['transactions'] = transactions
        
        # Test urinishlari
        attempts = []
        if AttestatsiyaTestAttempt:
            for a in AttestatsiyaTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'Attestatsiya', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': a.is_passed})
        if DTMTestAttempt:
            for a in DTMTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'DTM', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': a.is_passed})
        if IELTSTestAttempt:
            for a in IELTSTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'IELTS', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': getattr(a, 'is_passed', None)})
        if SATTestAttempt:
            for a in SATTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'SAT', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': getattr(a, 'is_passed', None)})
        if MilliyTestAttempt:
            for a in MilliyTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'Milliy', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': getattr(a, 'is_passed', None)})
        if UmumiyTestAttempt:
            for a in UmumiyTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'Umumiy', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': getattr(a, 'is_passed', None)})
        if FullTestAttempt:
            for a in FullTestAttempt.objects.filter(student=target_user).select_related('test'):
                attempts.append({'app': 'Full Test', 'title': a.test.title, 'score': a.score, 'date': a.completed_at or a.started_at, 'passed': getattr(a, 'is_passed', None)})
                
        # Saralash (eng oxirgisi birinchi)
        attempts.sort(key=lambda x: x['date'] if x['date'] else timezone.now(), reverse=True)
        context['attempts'] = attempts
        
    elif target_user.user_type == 'teacher':
        # Tranzaksiyalar (payouts)
        transactions = []
        if wallet:
            transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')
        context['transactions'] = transactions
        
        # Yaratilgan testlar
        tests_created = []
        if AttestatsiyaTest:
            for t in AttestatsiyaTest.objects.filter(author=target_user):
                tests_created.append({'app': 'Attestatsiya', 'title': t.title, 'status': t.status, 'price': t.price})
        if DTMTest:
            for t in DTMTest.objects.filter(author=target_user):
                tests_created.append({'app': 'DTM', 'title': t.title, 'status': t.status, 'price': t.price})
        if IELTSTest:
            for t in IELTSTest.objects.filter(author=target_user):
                tests_created.append({'app': 'IELTS', 'title': t.title, 'status': t.status, 'price': getattr(t, 'price', 0)})
        if SATTest:
            for t in SATTest.objects.filter(author=target_user):
                tests_created.append({'app': 'SAT', 'title': t.title, 'status': t.status, 'price': getattr(t, 'price', 0)})
        if MilliyTest:
            for t in MilliyTest.objects.filter(author=target_user):
                tests_created.append({'app': 'Milliy', 'title': t.title, 'status': t.status, 'price': getattr(t, 'price', 0)})
        if UmumiyTest:
            for t in UmumiyTest.objects.filter(author=target_user):
                tests_created.append({'app': 'Umumiy', 'title': t.title, 'status': t.status, 'price': getattr(t, 'price', 0)})
        if FullTest:
            for t in FullTest.objects.filter(author=target_user):
                tests_created.append({'app': 'Full Test', 'title': t.title, 'status': t.status, 'price': getattr(t, 'price', 0)})
                
        context['tests_created'] = tests_created
        
        # Ustoz ruxsatlari
        permissions = TeacherSubjectPermission.objects.filter(teacher=target_user)
        context['permissions'] = permissions
        
    elif target_user.user_type in ['admin', 'finance'] or getattr(target_user, 'is_superuser', False):
        # Moliya/Admin/Superadmin xodimlar uchun, barcha tranzaksiyalar yig'indisi
        context['finance_transactions'] = Transaction.objects.filter(sender=target_user).order_by('-created_at')
        
    return context
