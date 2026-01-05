from fastapi import FastAPI
import uvicorn

from app.routers.category_routers import category_router
from app.routers.book_routers import book_router
from app.routers.author_routers import author_router
from app.routers.publisher_routers import publisher_router
from app.routers.review_routers import review_router
from app.routers.search_routers import search_router
from app.routers.user_routers import user_router

app = FastAPI()
@app.get("/")
def root():
    return {"msg":"Book store api is running"}

app.include_router(book_router)
app.include_router(author_router)
app.include_router(user_router)
app.include_router(review_router)
app.include_router(category_router)
app.include_router(publisher_router)
app.include_router(search_router)


# if __name__ == "__main__":
#     uvicorn.run("app.main:app", host="192.168.5.207", port=5000, reload=True)

