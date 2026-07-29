from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def test_selection_view(request):
    """
    Foydalanuvchi qaysi test turini topshirmoqchi ekanini tanlaydigan sahifa.
    Faqat funksional app'lar (hozircha attestatsiya) haqiqiy linkka ega,
    qolganlari "Tez orada" belgisi bilan ko'rsatiladi.
    """
    test_types = [
        {'key': 'attestatsiya', 'name': 'Attestatsiya', 'icon': 'fa-graduation-cap', 'url_name': 'attestatsiya:student:available_tests', 'is_ready': True},
        {'key': 'dtm', 'name': 'DTM', 'icon': 'fa-bolt', 'url_name': None, 'is_ready': False},
        {'key': 'ielts', 'name': 'IELTS', 'icon': 'fa-globe', 'url_name': None, 'is_ready': False},
        {'key': 'sat', 'name': 'SAT', 'icon': 'fa-award', 'url_name': None, 'is_ready': False},
        {'key': 'milliy', 'name': 'Milliy sertifikat', 'icon': 'fa-shield', 'url_name': None, 'is_ready': False},
        {'key': 'umumiy', 'name': 'Umumiy (fan testlari)', 'icon': 'fa-book-open', 'url_name': None, 'is_ready': False},
    ]
    return render(request, 'core/test_selection.html', {'test_types': test_types})