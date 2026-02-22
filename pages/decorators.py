"""
Custom decorators for role-based access control in Django
"""
from functools import wraps
from django.shortcuts import redirect
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from .models import CustomUser


def role_required(*roles):
    """
    Decorator to restrict view access based on user roles.
    
    Usage:
        @role_required(CustomUser.Role.STUDENT)
        def student_only_view(request):
            ...
        
        @role_required(CustomUser.Role.TPC_ADMIN, CustomUser.Role.STUDENT)
        def admin_or_student_view(request):
            ...
    
    Args:
        *roles: One or more CustomUser.Role values that are allowed to access the view
    
    Returns:
        Decorated function that checks user role before executing
    
    Raises:
        PermissionDenied: If user is authenticated but doesn't have required role
        Redirects to login if user is not authenticated
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required  # First ensure user is logged in
        def wrapped_view(request, *args, **kwargs):
            # Check if user has any of the required roles
            if request.user.role in roles:
                return view_func(request, *args, **kwargs)
            else:
                # User is logged in but doesn't have the right role
                raise PermissionDenied("You don't have permission to access this page.")
        
        return wrapped_view
    return decorator


def student_required(view_func):
    """
    Decorator to restrict view access to Student users only.
    Shortcut for @role_required(CustomUser.Role.STUDENT)
    """
    return role_required(CustomUser.Role.STUDENT)(view_func)


def tpc_admin_required(view_func):
    """
    Decorator to restrict view access to TPC Admin users only.
    Shortcut for @role_required(CustomUser.Role.TPC_ADMIN)
    """
    return role_required(CustomUser.Role.TPC_ADMIN)(view_func)


def company_required(view_func):
    """
    Decorator to restrict view access to Company users only.
    Shortcut for @role_required(CustomUser.Role.COMPANY)
    """
    return role_required(CustomUser.Role.COMPANY)(view_func)
