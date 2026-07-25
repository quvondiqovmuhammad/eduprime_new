from django.shortcuts import render

def ielts_dashboard(request):
    return render(request, 'ielts/dashboard.html')
