from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def coach_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_coach and user.is_approved):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


def player_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_player:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper
