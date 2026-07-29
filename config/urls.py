from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('users.urls', namespace='users')),
    path('dtm/', include('dtm.urls')),
    path('ielts/', include('ielts.urls')),
    path('sat/', include('sat.urls')),
    path('milliy/', include('milliy.urls')),
    path('attestatsiya/', include('attestatsiya.urls')),
    path('umumiy/', include('umumiy.urls')),
    path('', include('core.urls', namespace='core')),
    path('boshqaruv/', include('boshqaruv.urls', namespace='boshqaruv')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
