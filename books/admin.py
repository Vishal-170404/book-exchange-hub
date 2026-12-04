from django.contrib import admin

from .models import Book, BorrowRequest


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "owner", "status", "listing_type", "created_at")
    list_filter = ("status", "listing_type", "category")
    search_fields = ("title", "author", "isbn", "owner__username")


@admin.register(BorrowRequest)
class BorrowRequestAdmin(admin.ModelAdmin):
    list_display = ("book", "requester", "status", "duration_days", "created_at")
    list_filter = ("status",)
