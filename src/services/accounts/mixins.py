from django.http import Http404
from django.shortcuts import redirect



class SuperUserMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:cross-auth')

        if not request.user.is_superuser:
            raise Http404
        return super().dispatch(request, *args, **kwargs)
