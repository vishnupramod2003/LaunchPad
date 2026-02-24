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
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required  # First ensure user is logged in
        def wrapped_view(request, *args, **kwargs):
            # Check if user has any of the required roles
            if request.user.role in roles:
                return view_func(request, *args, **kwargs)
            else:
                raise PermissionDenied("You don't have permission to access this page.")
        
        return wrapped_view
    return decorator

def student_required(view_func):
    return role_required(CustomUser.Role.STUDENT)(view_func)

def tpc_admin_required(view_func):
    return role_required(CustomUser.Role.TPC_ADMIN)(view_func)

def company_required(view_func):
    return role_required(CustomUser.Role.COMPANY)(view_func)

def alumni_required(view_func):
    return role_required(CustomUser.Role.ALUMNI)(view_func)