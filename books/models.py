from django.conf import settings
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from .validators import normalize_isbn, validate_isbn


class Book(models.Model):
    AVAILABLE = "available"
    RESERVED = "reserved"
    BORROWED = "borrowed"
    STATUS_CHOICES = [
        (AVAILABLE, "Available"),
        (RESERVED, "Reserved"),
        (BORROWED, "Borrowed"),
    ]

    LEND = "lend"
    SWAP = "swap"
    LISTING_CHOICES = [(LEND, "Lend"), (SWAP, "Swap")]

    CATEGORY_CHOICES = [
        ("textbook", "Textbook"),
        ("reference", "Reference manual"),
        ("exam_guide", "Exam guide"),
        ("other", "Other"),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books")
    title = models.CharField(max_length=200, validators=[MinLengthValidator(2)])
    author = models.CharField(max_length=150, validators=[MinLengthValidator(2)])
    isbn = models.CharField("ISBN", max_length=20, validators=[validate_isbn])
    edition = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(50)]
    )
    copies = models.PositiveSmallIntegerField(
        "number of copies", default=1, validators=[MinValueValidator(1), MaxValueValidator(20)]
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="textbook")
    listing_type = models.CharField(max_length=10, choices=LISTING_CHOICES, default=LEND)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=AVAILABLE)
    description = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.title} by {self.author}"

    def save(self, *args, **kwargs):
        self.isbn = normalize_isbn(self.isbn)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("books:detail", args=[self.pk])

    @property
    def is_available(self):
        return self.status == self.AVAILABLE


class BorrowRequest(models.Model):
    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (DECLINED, "Declined"),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="requests")
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_requests"
    )
    message = models.TextField(max_length=500, validators=[MinLengthValidator(10)])
    duration_days = models.PositiveSmallIntegerField(
        "days needed", default=14, validators=[MinValueValidator(1), MaxValueValidator(60)]
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.requester} -> {self.book} ({self.status})"
