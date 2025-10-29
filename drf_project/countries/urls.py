from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.urlpatterns import format_suffix_patterns
from .views import CountryViewSet, StatusViewSet, CountryImageViewSet

router = DefaultRouter()
router.register(r'', CountryViewSet, basename='country')

urlpatterns = [
    path('', include(router.urls)),
    path('status/', StatusViewSet.as_view({'get': 'list'}), name='status'),
    path('image/', CountryImageViewSet.as_view({'get': 'list'}), name='country-image'),
]