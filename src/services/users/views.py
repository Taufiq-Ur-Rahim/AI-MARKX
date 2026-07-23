import random
import string
from http.client import responses

from django.contrib import messages
from django.contrib.admin.forms import AdminPasswordChangeForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Permission, Group
from django.contrib.auth.views import PasswordChangeView
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.http import Http404, JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, UpdateView, DetailView, DeleteView
from src.core.filters import DynamicFilterBuilder
from src.core.forms import DynamicFormBuilder
from src.core.mixins import CustomPermissionMixin, CustomListViewMixin, CustomDeleteViewMixin
# from src.services.factories.notifier import send_member_password
from src.services.users.forms import GroupForm, UserCreateForm, UserProfileForm
from src.services.accounts.mixins import SuperUserMixin
from src.services.users.models import User


class UserListView(CustomListViewMixin):
    model = User
    permission_action = 'view'
    permission_prefix = 'users'
    filter_class = DynamicFilterBuilder(model, fields=['email', 'username'])



class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'users/password_change_form.html'
    success_url = reverse_lazy('users:password_change')

    def form_valid(self, form):
        response = super().form_valid(form)
        return response


class UserCreateView(CustomPermissionMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = "users/user_form.html"
    permission_action = 'add'
    permission_prefix = 'users'

    def get_success_url(self):
        return reverse_lazy('users:user_list')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        return form

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_staff = True
        user.is_active = True
        user.save()
        form.save_m2m()
        messages.success(self.request, "Organization member created.")
        return HttpResponseRedirect(self.get_success_url())


class UserUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "users/account_update.html"
    context_object_name = "form"
    form_class = UserProfileForm

    def get_object(self, queryset=None):
        return User.objects.get(id=self.request.user.id)

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("users:account_update")


class UserDetailView(CustomPermissionMixin, DetailView):
    model = User
    template_name = 'users/user_detail.html'
    permission_action = 'add'
    permission_prefix = 'users'

    def get_object(self, queryset=None):
        user = get_object_or_404(User, pk=self.kwargs.get('pk'))
        if (self.request.user.is_superuser or
                self.request.user == user or
             self.request.user.has_perm('users.view_user')):
            return user
        raise Http404("You do not have permission to view this user.")

    def get_context_data(self, **kwargs):
        context = super(UserDetailView, self).get_context_data(**kwargs)
        staff_user = get_object_or_404(User, id=self.kwargs.get('pk'))

        if self.request.user.is_superuser or self.request.user.has_perm('users.change_user'):
            # Get all permissions
            all_permissions = []
            content_types = ContentType.objects.all()
            for content_type in content_types:
                permissions = Permission.objects.filter(content_type=content_type)
                all_permissions.extend(permissions)

            # Get user's permissions
            user_permissions = staff_user.user_permissions.all()

            # Set checked attribute for permissions
            for permission in all_permissions:
                permission.checked = permission in user_permissions

            # Get all groups
            all_groups = Group.objects.all()

            # Set checked attribute for groups
            group_permissions = []
            for group in all_groups:
                group.checked = group in staff_user.groups.all()
                group_permissions.append(group)

            context['permission_list'] = all_permissions
            context['group_permission_list'] = group_permissions

        return context


class UserPasswordResetView(CustomPermissionMixin, View):

    def get_permission_name(self):
        return 'users.change_user'

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        form = AdminPasswordChangeForm(user=user)
        return render(request, 'users/user_password_reset_form.html', {'form': form, 'object': user})

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        form = AdminPasswordChangeForm(data=request.POST, user=user)
        if form.is_valid():
            form.save(commit=True)
            messages.success(request, f"{user.get_full_name()}'s password changed successfully.")
        return render(request, 'users/user_password_reset_form.html', {'form': form, 'object': user})


class UserDeleteView(CustomDeleteViewMixin):
    model = User
    permission_prefix = 'users'
    redirect_url = "users:user_list"

    def get_object(self, queryset=None):
        user = get_object_or_404(User, pk=self.kwargs.get('pk'))

        if self.request.user.id == user.id:
            raise PermissionDenied("You cannot delete your own account.")
        return user

class UserPermissionUpdate(View):
    def post(self, request, user_id):
        import json
        data = json.loads(request.body)
        permissions = data.get('permissions', [])
        group_permissions = data.get('group_permissions', [])
        user = User.objects.get(id=user_id)
        user.user_permissions.set(permissions)
        user.groups.set(group_permissions)
        return JsonResponse({'message': 'Permissions updated successfully'})

class UserGroupPermissionCreateView(SuperUserMixin, CreateView):
    model = Group
    form_class = GroupForm
    template_name = 'users/group_form.html'
    success_url = reverse_lazy('users:permission_add')

    def form_valid(self, form):
        messages.success(self.request, "Group Successfully Added ")
        return super().form_valid(form)


class UserGroupPermissionUpdateView(SuperUserMixin, UpdateView):
    model = Group
    form_class = GroupForm
    template_name = 'users/group_form.html'
    success_url = reverse_lazy('users:permission_add')

    def form_valid(self, form):
        messages.success(self.request, "Group Successfully Updated ")
        return super().form_valid(form)


class UserGroupPermissionDeleteView(SuperUserMixin, DeleteView):
    model = Group
    template_name = 'users/group_delete.html'

    def get_success_url(self, **kwargs):
        messages.success(self.request, "Group Successfully Deleted")
        user_id = self.kwargs.get('user_id')
        return reverse_lazy('users:user_detail', kwargs={'pk': user_id})
