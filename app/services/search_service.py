from http import HTTPStatus
from typing import List

from bson import ObjectId
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorClient

from app.models.pydantics.search_pydantics import (
    SearchBooks,
    BaseIdName,
    SearchAuthor,
    SearchCategory,
    SearchReview,
    SearchUser,
)


class SearchService:
    def __init__(self, db: AsyncIOMotorClient):
        self.db = db
        self.books = self.db.books
        self.reviews = self.db.reviews
        self.author = self.db.author
        self.publisher = self.db.publishers
        self.category = self.db.category
        self.users = self.db.users

    # ========================= SEARCH BOOKS =========================
    async def search_books(self, input_str: str) -> List[SearchBooks]:
        query = {
            "$or": [
                {"name": {"$regex": input_str, "$options": "i"}},
                {"description": {"$regex": input_str, "$options": "i"}},
                {"author.name": {"$regex": input_str, "$options": "i"}},
                {"category.name": {"$regex": input_str, "$options": "i"}},
            ]
        }

        cursor = self.books.find(query)
        books = []

        async for document in cursor:
            result = self.__replace_id(document)

            # ---------- AUTHOR ----------
            author_data = result.get("author")
            if isinstance(author_data, dict):
                result["author"] = BaseIdName(**author_data)
            else:
                result["author"] = await self.__get_author(author_data)

            # ---------- CATEGORY ----------
            result["category"] = await self.__get_category_detail(
                result["category"]["name"]
            )

            # ---------- PUBLISHER ----------
            publisher = await self.__get_publisher(result["id"])
            if publisher:
                result["publisher"] = publisher

            # ---------- REVIEWS ----------
            review = await self.__get_review_detail(result["id"])
            result["average_rating"] = review["avg_rating"]
            result["total_reviews"] = review["total_reviews"]

            books.append(SearchBooks(**result))

        return books

    # ========================= SEARCH AUTHOR =========================
    async def search_author(self, input_str: str) -> List[SearchAuthor]:
        query = {
            "$or": [
                {"name": {"$regex": input_str, "$options": "i"}},
                {"gender": {"$regex": input_str, "$options": "i"}},
            ]
        }

        cursor = self.author.find(query)
        authors = []

        async for document in cursor:
            result = self.__replace_id(document)
            books = await self.get_book_details(result["id"])
            result["latest_books"] = books[:1]
            result["total_published"] = len(books)
            authors.append(SearchAuthor(**result))

        return authors

    # ========================= SEARCH CATEGORY =========================
    async def search_category(self, input_str: str) -> List[SearchCategory]:
        query = {
            "$or": [
                {"name": {"$regex": input_str, "$options": "i"}},
                {"description": {"$regex": input_str, "$options": "i"}},
            ]
        }

        cursor = self.category.find(query)
        categories = []

        async for document in cursor:
            result = self.__replace_id(document)
            categories.append(SearchCategory(**result))

        return categories

    # ========================= SEARCH REVIEWS =========================
    async def search_reviews(self, input_str: str) -> List[SearchReview]:
        query = {
            "content": {"$regex": input_str, "$options": "i"}
        }

        cursor = self.reviews.find(query)
        reviews = []

        async for document in cursor:
            result = self.__replace_id(document)
            result["created_by"] = await self.__get_user_detail(result["created_by"])
            result["book"] = await self.__get_book(result["book"])
            reviews.append(SearchReview(**result))

        return reviews

    # ========================= SEARCH USERS =========================
    async def search_user(self, input_str: str) -> List[SearchUser]:
        query = {
            "$or": [
                {"name": {"$regex": input_str, "$options": "i"}},
                {"email": {"$regex": input_str, "$options": "i"}},
                {"gender": {"$regex": input_str, "$options": "i"}},
                {"phone_number": {"$regex": input_str, "$options": "i"}},
            ]
        }

        cursor = self.users.find(query)
        users = []

        async for document in cursor:
            result = self.__replace_id(document)
            users.append(SearchUser(**result))

        return users

    # ========================= HELPERS =========================
    async def get_book_details(self, author_id: str):
        cursor = self.books.find({"author.id": author_id})
        books = []

        async for book in cursor:
            book = self.__replace_id(book)
            books.append(BaseIdName(**book))

        return books

    async def __get_author(self, author_id: str) -> BaseIdName:
        if not author_id or not ObjectId.is_valid(author_id):
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Invalid author id",
            )

        author = await self.author.find_one({"_id": ObjectId(author_id)})
        if not author:
            raise HTTPException(
                status_code=HTTPStatus.NOT_FOUND,
                detail="Author not found",
            )

        author = self.__replace_id(author)
        return BaseIdName(**author)

    async def __get_category_detail(self, category_name: str) -> BaseIdName:
        category = await self.category.find_one({"name": category_name})
        if not category:
            raise HTTPException(
                status_code=HTTPStatus.NOT_FOUND,
                detail="Category not found",
            )

        category = self.__replace_id(category)
        return BaseIdName(**category)

    async def __get_publisher(self, book_id: str):
        publisher = await self.publisher.find_one({"books": book_id})
        if not publisher:
            return None
        return self.__replace_id(publisher)

    async def __get_user_detail(self, user_id: str) -> BaseIdName:
        user = await self.users.find_one({"_id": ObjectId(user_id)})
        user = self.__replace_id(user)
        return BaseIdName(**user)

    async def __get_book(self, book_id: str) -> BaseIdName:
        book = await self.books.find_one({"_id": ObjectId(book_id)})
        book = self.__replace_id(book)
        return BaseIdName(**book)

    async def __get_review_detail(self, book_id: str) -> dict:
        total_reviews = 0
        total_ratings = 0

        cursor = self.reviews.find({"book": book_id})

        async for review in cursor:
            total_reviews += 1
            total_ratings += review.get("rating", 0)

        avg_rating = round(total_ratings / total_reviews, 2) if total_reviews else 0

        return {
            "avg_rating": avg_rating,
            "total_reviews": total_reviews,
        }

    @staticmethod
    def __replace_id(document: dict) -> dict:
        document["id"] = str(document.pop("_id"))
        return document
