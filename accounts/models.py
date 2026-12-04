from django.conf import settings
from django.db import models

from .validators import validate_avatar


class Profile(models.Model):
    """Extra information for every user, including the profile image."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    avatar = models.ImageField(upload_to="avatars/", blank=True, validators=[validate_avatar])
    bio = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    def save(self, *args, **kwargs):
        # Remove the previous image file when it is replaced or cleared.
        if self.pk:
            old = Profile.objects.filter(pk=self.pk).first()
            if old and old.avatar and old.avatar != self.avatar:
                old.avatar.delete(save=False)
        super().save(*args, **kwargs)
