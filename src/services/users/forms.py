from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.forms import ModelForm

from src.services.users.models import User



class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'profile_image', 'username', 'phone_number', 'gender', 'date_of_birth']
        widgets = {'date_of_birth': forms.DateInput(attrs={'type': 'date'})}


class UserCreateForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['profile_image', 'first_name', 'last_name', 'email', 'username','gender',]


class GroupForm(ModelForm):
    class Meta:
        model = Group
        fields = "__all__"
