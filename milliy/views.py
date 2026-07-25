from django.shortcuts import render

def milliy_dashboard(request):
    return render(request, 'milliy/dashboard.html')
