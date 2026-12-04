from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Book, BorrowRequest
from .validators import validate_isbn

User = get_user_model()


def book_data(**overrides):
    data = {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "isbn": "978-0-13-235088-4",
        "edition": 1,
        "copies": 1,
        "category": "textbook",
        "listing_type": "lend",
        "status": "available",
        "description": "",
    }
    data.update(overrides)
    return data


class IsbnValidatorTests(TestCase):
    def test_valid_isbn13(self):
        validate_isbn("978-0-13-235088-4")

    def test_valid_isbn10(self):
        validate_isbn("0-306-40615-2")

    def test_wrong_check_digit(self):
        with self.assertRaises(ValidationError):
            validate_isbn("978-0-13-235088-5")

    def test_garbage(self):
        with self.assertRaises(ValidationError):
            validate_isbn("hello-world")


class BookCrudTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "o@example.com", "pass12345!")
        self.other = User.objects.create_user("other", "x@example.com", "pass12345!")
        self.book = Book.objects.create(
            owner=self.owner, title="Algorithms", author="CLRS", isbn="9780262033848"
        )

    def test_create_requires_login(self):
        response = self.client.get(reverse("books:create"))
        self.assertEqual(response.status_code, 302)

    def test_create_valid_book(self):
        self.client.login(username="owner", password="pass12345!")
        response = self.client.post(reverse("books:create"), book_data())
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Book.objects.filter(title="Clean Code", owner=self.owner).exists())

    def test_create_rejects_invalid_input(self):
        self.client.login(username="owner", password="pass12345!")
        response = self.client.post(
            reverse("books:create"),
            book_data(title="  ", isbn="123", edition=0, copies=99, status="lost"),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        for field in ("title", "isbn", "edition", "copies", "status"):
            self.assertIn(field, form.errors)

    def test_owner_can_update(self):
        self.client.login(username="owner", password="pass12345!")
        response = self.client.post(
            reverse("books:update", args=[self.book.pk]),
            book_data(title="Algorithms 2", isbn="9780262033848", status="reserved"),
        )
        self.assertEqual(response.status_code, 302)
        self.book.refresh_from_db()
        self.assertEqual(self.book.title, "Algorithms 2")
        self.assertEqual(self.book.status, "reserved")

    def test_non_owner_cannot_update_or_delete(self):
        self.client.login(username="other", password="pass12345!")
        self.assertEqual(self.client.get(reverse("books:update", args=[self.book.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("books:delete", args=[self.book.pk])).status_code, 403)
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_owner_can_delete(self):
        self.client.login(username="owner", password="pass12345!")
        response = self.client.post(reverse("books:delete", args=[self.book.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Book.objects.filter(pk=self.book.pk).exists())


class PaginationTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user("p", "p@example.com", "pass12345!")
        for i in range(13):
            Book.objects.create(owner=owner, title=f"Book {i}", author="Author", isbn="9780262033848")

    def test_first_page_has_six(self):
        response = self.client.get(reverse("books:catalog"))
        self.assertEqual(len(response.context["page_obj"]), 6)

    def test_out_of_range_shows_last_page(self):
        response = self.client.get(reverse("books:catalog"), {"page": 999})
        self.assertEqual(response.status_code, 200)
        page = response.context["page_obj"]
        self.assertEqual(page.number, page.paginator.num_pages)

    def test_non_numeric_page_shows_first(self):
        response = self.client.get(reverse("books:catalog"), {"page": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)


class RequestFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "o@example.com", "pass12345!")
        self.reader = User.objects.create_user("reader", "r@example.com", "pass12345!")
        self.book = Book.objects.create(
            owner=self.owner, title="Algorithms", author="CLRS", isbn="9780262033848"
        )

    def test_cannot_request_own_book(self):
        self.client.login(username="owner", password="pass12345!")
        self.client.post(
            reverse("books:request", args=[self.book.pk]),
            {"message": "I would like this book please", "duration_days": 7},
        )
        self.assertEqual(BorrowRequest.objects.count(), 0)

    def test_request_and_approve(self):
        self.client.login(username="reader", password="pass12345!")
        self.client.post(
            reverse("books:request", args=[self.book.pk]),
            {"message": "I need this for my exam", "duration_days": 7},
        )
        borrow = BorrowRequest.objects.get()
        self.client.logout()
        self.client.login(username="owner", password="pass12345!")
        self.client.post(reverse("books:decide", args=[borrow.pk]), {"action": "approve"})
        borrow.refresh_from_db()
        self.book.refresh_from_db()
        self.assertEqual(borrow.status, BorrowRequest.APPROVED)
        self.assertEqual(self.book.status, Book.RESERVED)
