from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from books.models import Book

SAMPLE_BOOKS = [
    ("Introduction to Algorithms", "Thomas H. Cormen", "9780262033848", 3, "textbook"),
    ("Clean Code", "Robert C. Martin", "9780132350884", 1, "reference"),
    ("Operating System Concepts", "Abraham Silberschatz", "9781119800361", 10, "textbook"),
    ("Database System Concepts", "Abraham Silberschatz", "9780078022159", 6, "textbook"),
    ("Computer Networks", "Andrew S. Tanenbaum", "9780132126953", 5, "textbook"),
    ("The C Programming Language", "Brian W. Kernighan", "9780131103627", 2, "reference"),
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell", "9780134610993", 4, "textbook"),
    ("Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "9781259676512", 8, "textbook"),
    ("GATE CS Previous Years Solved Papers", "Made Easy Team", "9788193378120", 1, "exam_guide"),
    ("Computer Organization and Design", "David Patterson", "9780128122754", 5, "textbook"),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "9781449373320", 1, "reference"),
    ("Python Crash Course", "Eric Matthes", "9781593279288", 3, "other"),
    ("Pattern Recognition and Machine Learning", "Christopher Bishop", "9780387310732", 1, "textbook"),
    ("Software Engineering", "Ian Sommerville", "9780133943030", 10, "textbook"),
]


class Command(BaseCommand):
    help = "Create two demo users and sample book listings (to demonstrate pagination)."

    def handle(self, *args, **options):
        User = get_user_model()
        owners = []
        for name in ("alice", "bob"):
            user, created = User.objects.get_or_create(
                username=name, defaults={"email": f"{name}@example.com"}
            )
            if created:
                user.set_password("Demo@12345")
                user.save()
            owners.append(user)

        statuses = [Book.AVAILABLE, Book.AVAILABLE, Book.RESERVED, Book.BORROWED]
        created_count = 0
        for i, (title, author, isbn, edition, category) in enumerate(SAMPLE_BOOKS):
            owner = owners[i % 2]
            _, created = Book.objects.get_or_create(
                owner=owner,
                isbn=isbn,
                defaults={
                    "title": title,
                    "author": author,
                    "edition": edition,
                    "category": category,
                    "listing_type": Book.LEND if i % 3 else Book.SWAP,
                    "status": statuses[i % len(statuses)],
                    "copies": 1 + i % 3,
                    "description": "Good condition, shared for fellow postgraduate residents.",
                },
            )
            created_count += int(created)
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {created_count} books. Demo logins: alice / bob, password Demo@12345"
        ))
