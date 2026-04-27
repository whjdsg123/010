from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from .models import (
    Department, Major, Grade, StudentProfile, TeacherProfile, EnterpriseProfile
)
from .serializers import (
    UserSerializer, UserCreateSerializer, DepartmentSerializer, MajorSerializer,
    GradeSerializer, StudentProfileSerializer, TeacherProfileSerializer, EnterpriseProfileSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action in ['create', 'list']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='me')
    def get_current_user(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=['put', 'patch'], url_path='me')
    def update_current_user(self, request):
        partial = request.method == 'PATCH'
        serializer = self.get_serializer(request.user, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class MajorViewSet(viewsets.ModelViewSet):
    queryset = Major.objects.select_related('department').all()
    serializer_class = MajorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class GradeViewSet(viewsets.ModelViewSet):
    queryset = Grade.objects.all()
    serializer_class = GradeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user', 'major', 'grade').all()
    serializer_class = StudentProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_admin or user.is_career_center:
            return super().get_queryset()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                if teacher.department:
                    return super().get_queryset().filter(major__department=teacher.department)
            except TeacherProfile.DoesNotExist:
                pass
        elif user.is_student:
            try:
                return super().get_queryset().filter(user=user)
            except StudentProfile.DoesNotExist:
                pass
        return super().get_queryset().none()

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='my-profile')
    def get_my_profile(self, request):
        try:
            profile = StudentProfile.objects.select_related('user', 'major', 'grade').get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response({'detail': '学生档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class TeacherProfileViewSet(viewsets.ModelViewSet):
    queryset = TeacherProfile.objects.select_related('user', 'department').all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_admin or user.is_career_center:
            return super().get_queryset()
        elif user.is_teacher:
            try:
                return super().get_queryset().filter(user=user)
            except TeacherProfile.DoesNotExist:
                pass
        return super().get_queryset().none()

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='my-profile')
    def get_my_profile(self, request):
        try:
            profile = TeacherProfile.objects.select_related('user', 'department').get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class EnterpriseProfileViewSet(viewsets.ModelViewSet):
    queryset = EnterpriseProfile.objects.select_related('user').all()
    serializer_class = EnterpriseProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_admin or user.is_career_center:
            return super().get_queryset()
        elif user.is_enterprise:
            try:
                return super().get_queryset().filter(user=user)
            except EnterpriseProfile.DoesNotExist:
                pass
        return super().get_queryset().none()

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='my-profile')
    def get_my_profile(self, request):
        try:
            profile = EnterpriseProfile.objects.select_related('user').get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except EnterpriseProfile.DoesNotExist:
            return Response({'detail': '企业档案不存在'}, status=status.HTTP_404_NOT_FOUND)
