from django.urls import path

from src.services.users.views import UserUpdateView, UserPasswordChangeView, UserCreateView, UserDetailView, \
    UserDeleteView, UserPasswordResetView, UserGroupPermissionCreateView, UserGroupPermissionUpdateView, \
    UserGroupPermissionDeleteView, UserPermissionUpdate, UserListView

app_name = "users"

urlpatterns = [path('user/update/', UserUpdateView.as_view(), name='user_update'),
    path('user/password-change/', UserPasswordChangeView.as_view(), name='password_change'),
    path('users/', UserListView.as_view(), name='user_list'),
    path('user/<int:pk>/', UserDetailView.as_view(), name='user_detail'),
    path('user/add/', UserCreateView.as_view(), name='user_create'),
    path('user/<int:pk>/change/', UserUpdateView.as_view(), name='user_update'),
    path('user/<int:pk>/delete/', UserDeleteView.as_view(), name='user_delete'),
    path('user/<int:pk>/password/set/', UserPasswordResetView.as_view(), name='user_password_reset'),
    path('permission/add/', UserGroupPermissionCreateView.as_view(), name='permission_add'),
    path('permission/<int:pk>/update/', UserGroupPermissionUpdateView.as_view(), name='permission_update'),
    path('permission/<int:pk>/delete/<int:user_id>/', UserGroupPermissionDeleteView.as_view(),
         name='permission_delete'),
    path('user/<int:user_id>/permission/update/', UserPermissionUpdate.as_view(), name='user_permission_update'), ]

urlpatterns += [path('user-create/', UserCreateView.as_view(), name='user-create'), ]
