from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver
from django_resized import ResizedImageField
from phonenumber_field.modelfields import PhoneNumberField

from src.core.bll import get_action_urls

class User(AbstractUser):
    allowed_actions = ["detail", "delete","export_excel","export_csv"]

    email = models.EmailField(unique=True, max_length=200)
    profile_image = ResizedImageField(
        upload_to='users/images/profiles/', null=True, blank=True, size=[250, 250], quality=75, force_format='PNG',
        help_text='size of logo must be 250*250 and format must be png image file', crop=['middle', 'center']
    )
    phone_number = PhoneNumberField(null=True, blank=True)
    gender = models.CharField(
        max_length=200, choices=[
            ('male', 'Male'),
            ('female', 'Female'),
            ('other', 'Other')
        ], help_text="Select Gender", default='male')
    address = models.CharField(max_length=255, null=True, blank=False)
    city = models.CharField(max_length=255, null=True, blank=False)
    state = models.CharField(max_length=255, null=True, blank=False)

    date_of_birth = models.DateField(null=True, blank=True)

    REQUIRED_FIELDS = ["username"]
    USERNAME_FIELD = "email"

    class Meta:
        ordering = ['-id']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.username

    def delete(self, *args, **kwargs):
        self.profile_image.delete(save=True)
        super(User, self).delete(*args, **kwargs)

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['first_name', 'last_name', 'email', 'username', 'is_staff', 'is_superuser', 'is_active']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid="user_registered")
def on_user_registration(sender, instance, created, **kwargs):
    """
    :TOPIC if user creates at any point the statistics model will be initialized
    :param sender:
    :param instance:
    :param created:
    :param kwargs:
    :return:
    """
    pass