from rest_framework import permissions

from core.models import UserAccount


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserAccount.ROLE_ADMIN


class IsFinance(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserAccount.ROLE_FINANCE


class IsProjectManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserAccount.ROLE_PROJECT_MANAGER


class IsAdminOrFinance(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.role in [UserAccount.ROLE_ADMIN, UserAccount.ROLE_FINANCE]


class IsAdminOrProjectManager(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.role in [UserAccount.ROLE_ADMIN, UserAccount.ROLE_PROJECT_MANAGER]


class IsProjectManagerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.role in [UserAccount.ROLE_ADMIN, UserAccount.ROLE_PROJECT_MANAGER]
