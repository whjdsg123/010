from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, DepartmentViewSet, MajorViewSet, GradeViewSet,
    StudentProfileViewSet, TeacherProfileViewSet, EnterpriseProfileViewSet
)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'departments', DepartmentViewSet, basename='department')
router.register(r'majors', MajorViewSet, basename='major')
router.register(r'grades', GradeViewSet, basename='grade')
router.register(r'student-profiles', StudentProfileViewSet, basename='student-profile')
router.register(r'teacher-profiles', TeacherProfileViewSet, basename='teacher-profile')
router.register(r'enterprise-profiles', EnterpriseProfileViewSet, basename='enterprise-profile')

urlpatterns = [
    path('', include(router.urls)),
]
