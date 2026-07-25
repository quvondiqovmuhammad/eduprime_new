from django.shortcuts import render

def sat_dashboard(request):
    return render(request, 'sat/dashboard.html')
