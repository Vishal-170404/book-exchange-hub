import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Book, BorrowRequest
from .validators import normalize_isbn


class StyledFormMixin:
    """Adds the `input` CSS class to every widget except checkboxes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} input".strip()


class BookForm(StyledFormMixin, forms.ModelForm):
    """Create / update a listing. Server-side rules mirror the HTML5/JS rules."""

    class Meta:
        model = Book
        fields = [
            "title", "author", "isbn", "edition", "copies",
            "category", "listing_type", "status", "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "e.g. Introduction to Algorithms",
                "minlength": 2, "maxlength": 200, "required": True,
            }),
            "author": forms.TextInput(attrs={
                "placeholder": "e.g. Thomas H. Cormen",
                "minlength": 2, "maxlength": 150, "required": True,
            }),
            "isbn": forms.TextInput(attrs={
                "placeholder": "978-0-13-235088-4 or 0-306-40615-2",
                "maxlength": 20, "required": True, "data-isbn": "true",
                "pattern": r"[0-9Xx\- ]{10,20}",
                "title": "10 or 13 digits; hyphens allowed",
            }),
            "edition": forms.NumberInput(attrs={"min": 1, "max": 50}),
            "copies": forms.NumberInput(attrs={"min": 1, "max": 20}),
            "description": forms.Textarea(attrs={
                "rows": 4, "maxlength": 1000,
                "placeholder": "Condition, course/module, notes on swapping...",
            }),
        }
        help_texts = {
            "isbn": "10 or 13 digits, hyphens allowed. The check digit is verified.",
            "edition": "Between 1 and 50.",
            "copies": "Between 1 and 20.",
            "status": "Only Available books can be requested.",
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if not re.search(r"[A-Za-z0-9]", title):
            raise ValidationError("Title must contain letters or numbers.")
        return title

    def clean_author(self):
        author = " ".join(self.cleaned_data["author"].split())
        if not re.search(r"[A-Za-z]", author):
            raise ValidationError("Author name must contain letters.")
        return author

    def clean_isbn(self):
        isbn = normalize_isbn(self.cleaned_data["isbn"])
        if self.owner is not None:
            clash = Book.objects.filter(owner=self.owner, isbn=isbn)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise ValidationError(
                    "You have already listed a book with this ISBN. Increase its copy count instead."
                )
        return isbn


class BorrowRequestForm(StyledFormMixin, forms.ModelForm):
    """Borrowing / swap inquiry sent to the owner of a book."""

    class Meta:
        model = BorrowRequest
        fields = ["message", "duration_days"]
        widgets = {
            "message": forms.Textarea(attrs={
                "rows": 3, "minlength": 10, "maxlength": 500, "required": True,
                "placeholder": "Hi! I need this for my exam next month...",
            }),
            "duration_days": forms.NumberInput(attrs={"min": 1, "max": 60}),
        }
        help_texts = {
            "message": "At least 10 characters.",
            "duration_days": "Between 1 and 60 days.",
        }

    def __init__(self, *args, book=None, requester=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.book = book
        self.requester = requester

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise ValidationError("Please write at least 10 characters.")
        return message

    def clean(self):
        cleaned = super().clean()
        if self.book is None or self.requester is None:
            return cleaned
        if self.book.owner_id == self.requester.id:
            raise ValidationError("You cannot request your own book.")
        if not self.book.is_available:
            raise ValidationError("This book is not available right now.")
        already = BorrowRequest.objects.filter(
            book=self.book, requester=self.requester, status=BorrowRequest.PENDING
        ).exists()
        if already:
            raise ValidationError("You already have a pending request for this book.")
        return cleaned
