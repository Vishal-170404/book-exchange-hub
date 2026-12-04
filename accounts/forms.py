from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile
from .validators import ALLOWED_AVATAR_EXTENSIONS, validate_avatar

User = get_user_model()

AVATAR_ATTRS = {
    "accept": ",".join(f".{ext}" for ext in ALLOWED_AVATAR_EXTENSIONS),
    "data-avatar": "true",
}


class StyledFormMixin:
    """Adds the `input` CSS class to every widget except checkboxes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} input".strip()


class StyledAuthenticationForm(StyledFormMixin, AuthenticationForm):
    pass


class SignupForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, help_text="Used for book-exchange notifications.")
    avatar = forms.ImageField(
        required=False,
        validators=[validate_avatar],
        widget=forms.FileInput(attrs=AVATAR_ATTRS),
        help_text="Optional. JPG, PNG or GIF, max 2 MB.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        avatar = self.cleaned_data.get("avatar")
        if commit and avatar:
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.avatar = avatar
            profile.save()
        return user


class UserUpdateForm(StyledFormMixin, forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        clash = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileUpdateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("avatar", "bio")
        widgets = {
            "avatar": forms.ClearableFileInput(attrs=AVATAR_ATTRS),
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        }
        help_texts = {"avatar": "JPG, PNG or GIF, max 2 MB."}
