from django.shortcuts import render

def dtm_dashboard(request):
    return render(request, 'dtm/dashboard.html')
