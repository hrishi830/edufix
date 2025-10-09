from django.contrib import admin
from django.urls import path, include
from django.conf import settings # <-- MISSING: Required for settings.DEBUG
from django.conf.urls.static import static # <-- MISSING: Required for static() function

from doubts import views as doubts_views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Django admin
    path("admin/", admin.site.urls),

    # Custom Authentication Paths
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('signup/', doubts_views.signup_view, name='signup'),
    path('accounts/', include('django.contrib.auth.urls')),
    # Doubts app
    path("doubts/", include("doubts.urls")),
    
    # Homepage
    path("", doubts_views.doubt_list, name="home"),
]

# --- Media File Configuration (Only in Development) ---
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)