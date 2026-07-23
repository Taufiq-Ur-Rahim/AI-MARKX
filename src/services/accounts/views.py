import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.core.files.storage import FileSystemStorage
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import View, UpdateView
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.contrib.auth.mixins import LoginRequiredMixin

from src.services.accounts.forms import UserProfileForm, User


class HomeView(View):
    def get(self, request):
        return redirect('account_login')


@method_decorator(login_required, name='dispatch')
class CrossAuthView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('/ml/dashboard/')
        return redirect('account_login')


@method_decorator(login_required, name='dispatch')
class LogoutView(View):

    def get(self, request):
        logout(request)
        return redirect('account_login')


class UserUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "accounts/account_update.html"
    context_object_name = "form"
    form_class = UserProfileForm

    def get_object(self, queryset=None):
        return User.objects.get(id=self.request.user.id)

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("accounts:account_update")


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'accounts/password_change_form.html'
    success_url = reverse_lazy('accounts:password_change')

    def form_valid(self, form):
        response = super().form_valid(form)
        return response
