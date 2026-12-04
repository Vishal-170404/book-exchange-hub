from django.urls import path

from . import views

app_name = "books"

urlpatterns = [
    path("", views.home, name="home"),
    path("books/", views.catalog, name="catalog"),
    path("books/new/", views.book_create, name="create"),
    path("books/<int:pk>/", views.book_detail, name="detail"),
    path("books/<int:pk>/edit/", views.book_update, name="update"),
    path("books/<int:pk>/delete/", views.book_delete, name="delete"),
    path("books/<int:pk>/request/", views.request_book, name="request"),
    path("requests/<int:pk>/decide/", views.decide_request, name="decide"),
    path("my-books/", views.my_books, name="my_books"),
    path("my-requests/", views.my_requests, name="my_requests"),
]
