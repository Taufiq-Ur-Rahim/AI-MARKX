from django.urls import path
from .views import LogoutView, UserUpdateView, UserPasswordChangeView, CrossAuthView, HomeView

app_name = 'accounts'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('accounts/cross-auth/', CrossAuthView.as_view(), name='cross-auth'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('accounts/user/update/', UserUpdateView.as_view(), name='account_update'),
    path('accounts/password-change/', UserPasswordChangeView.as_view(), name='password_change'),
]