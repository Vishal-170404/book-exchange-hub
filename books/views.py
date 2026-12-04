from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BookForm, BorrowRequestForm
from .models import Book, BorrowRequest

BOOKS_PER_PAGE = 6


def paginate(request, queryset, per_page=BOOKS_PER_PAGE):
    """Paginate safely: bad or out-of-range page numbers never raise an error."""
    paginator = Paginator(queryset, per_page)
    raw = request.GET.get("page")
    page_obj = paginator.get_page(raw)  # invalid -> page 1, too large -> last page
    if raw is not None:
        try:
            requested = int(raw)
        except (TypeError, ValueError):
            requested = None
        if requested != page_obj.number:
            messages.warning(
                request,
                f"Page '{raw}' does not exist - showing page {page_obj.number} of "
                f"{paginator.num_pages} instead.",
            )
    return page_obj


def home(request):
    available = Book.objects.filter(status=Book.AVAILABLE)
    context = {
        "latest": available.select_related("owner", "owner__profile")[:3],
        "stats": {
            "books": Book.objects.count(),
            "available": available.count(),
            "members": get_user_model().objects.count(),
        },
    }
    return render(request, "home.html", context)


def catalog(request):
    queryset = Book.objects.select_related("owner", "owner__profile")

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    category = request.GET.get("category", "")
    listing_type = request.GET.get("listing_type", "")

    if q:
        queryset = queryset.filter(
            Q(title__icontains=q)
            | Q(author__icontains=q)
            | Q(isbn__icontains=q.replace("-", "").replace(" ", ""))
        )
    if status in dict(Book.STATUS_CHOICES):
        queryset = queryset.filter(status=status)
    else:
        status = ""
    if category in dict(Book.CATEGORY_CHOICES):
        queryset = queryset.filter(category=category)
    else:
        category = ""
    if listing_type in dict(Book.LISTING_CHOICES):
        queryset = queryset.filter(listing_type=listing_type)
    else:
        listing_type = ""

    page_obj = paginate(request, queryset)

    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "querystring": params.urlencode(),
        "q": q,
        "status": status,
        "category": category,
        "listing_type": listing_type,
        "status_choices": Book.STATUS_CHOICES,
        "category_choices": Book.CATEGORY_CHOICES,
        "listing_choices": Book.LISTING_CHOICES,
    }
    return render(request, "books/catalog.html", context)


def _detail_context(request, book, request_form=None):
    is_owner = request.user.is_authenticated and book.owner_id == request.user.id
    pending = None
    incoming = None
    if is_owner:
        incoming = book.requests.select_related("requester", "requester__profile")
    elif request.user.is_authenticated:
        pending = book.requests.filter(
            requester=request.user, status=BorrowRequest.PENDING
        ).first()
        if request_form is None and book.is_available and pending is None:
            request_form = BorrowRequestForm(book=book, requester=request.user)
    return {
        "book": book,
        "is_owner": is_owner,
        "request_form": request_form,
        "pending_request": pending,
        "incoming_requests": incoming,
    }


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("owner", "owner__profile"), pk=pk)
    return render(request, "books/detail.html", _detail_context(request, book))


@login_required
def book_create(request):
    if request.method == "POST":
        form = BookForm(request.POST, owner=request.user)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            messages.success(request, f"'{book.title}' has been listed.")
            return redirect(book)
    else:
        form = BookForm(owner=request.user)
    return render(
        request,
        "books/book_form.html",
        {"form": form, "heading": "List a new book", "submit_label": "Publish listing"},
    )


def _get_owned_book_or_403(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.owner_id != request.user.id:
        raise PermissionDenied("Only the owner of a listing can change or delete it.")
    return book


@login_required
def book_update(request, pk):
    book = _get_owned_book_or_403(request, pk)
    if request.method == "POST":
        form = BookForm(request.POST, instance=book, owner=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Listing updated.")
            return redirect(book)
    else:
        form = BookForm(instance=book, owner=request.user)
    return render(
        request,
        "books/book_form.html",
        {"form": form, "heading": f"Edit '{book.title}'", "submit_label": "Save changes", "book": book},
    )


@login_required
def book_delete(request, pk):
    book = _get_owned_book_or_403(request, pk)
    if request.method == "POST":
        title = book.title
        book.delete()
        messages.success(request, f"'{title}' has been deleted.")
        return redirect("books:my_books")
    return render(request, "books/confirm_delete.html", {"book": book})


@login_required
def my_books(request):
    page_obj = paginate(request, Book.objects.filter(owner=request.user), per_page=8)
    return render(request, "books/my_books.html", {"page_obj": page_obj, "querystring": ""})


@login_required
def my_requests(request):
    queryset = BorrowRequest.objects.filter(requester=request.user).select_related(
        "book", "book__owner"
    )
    page_obj = paginate(request, queryset, per_page=8)
    return render(request, "books/my_requests.html", {"page_obj": page_obj, "querystring": ""})


@login_required
@require_POST
def request_book(request, pk):
    book = get_object_or_404(Book.objects.select_related("owner", "owner__profile"), pk=pk)
    form = BorrowRequestForm(request.POST, book=book, requester=request.user)
    if form.is_valid():
        borrow = form.save(commit=False)
        borrow.book = book
        borrow.requester = request.user
        borrow.save()
        messages.success(request, "Your request was sent to the owner.")
        return redirect(book)
    return render(request, "books/detail.html", _detail_context(request, book, form))


@login_required
@require_POST
def decide_request(request, pk):
    borrow = get_object_or_404(BorrowRequest.objects.select_related("book"), pk=pk)
    book = borrow.book
    if book.owner_id != request.user.id:
        raise PermissionDenied("Only the book owner can answer requests.")

    action = request.POST.get("action")
    if borrow.status != BorrowRequest.PENDING:
        messages.warning(request, "This request was already answered.")
    elif action == "approve":
        if not book.is_available:
            messages.warning(request, "The book is no longer available, so it cannot be approved.")
        else:
            with transaction.atomic():
                borrow.status = BorrowRequest.APPROVED
                borrow.save(update_fields=["status"])
                book.status = Book.RESERVED
                book.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Request approved - '{book.title}' is now reserved.")
    elif action == "decline":
        borrow.status = BorrowRequest.DECLINED
        borrow.save(update_fields=["status"])
        messages.info(request, "Request declined.")
    else:
        messages.error(request, "Unknown action.")
    return redirect(book)
