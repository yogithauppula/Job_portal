"""Root URL configuration for the HirePulse Job Portal."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "HirePulse Admin Panel"
admin.site.site_title = "HirePulse Job Portal Admin"
admin.site.index_title = "Platform Management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("applications/", include("applications.urls")),
    path("", include("jobs.urls")),
]

# Custom error handlers (friendly pages when DEBUG=False)
handler403 = "accounts.views.permission_denied_view"
handler404 = "accounts.views.page_not_found_view"

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
