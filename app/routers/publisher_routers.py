from typing import List

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorClient

from app.database import get_database
from app.models.pydantics.publisher_pydantics import PublisherResponse, PublisherCreate, PublisherUpdate
from app.services.publisher_service import PublisherService

publisher_router = APIRouter(
    prefix="/publishers",
    tags=["publishers"],
)


@publisher_router.get("/", response_model=List[PublisherResponse])
async def retrieve_publishers(db: AsyncIOMotorClient = Depends(get_database)):
    service = PublisherService(db)
    return await service.retrieve_publishers()


@publisher_router.post("/", response_model=PublisherResponse)
async def create_publisher(publisher_request: PublisherCreate, db: AsyncIOMotorClient = Depends(get_database)):
    service = PublisherService(db)
    return await service.create_publisher(publisher_request)


@publisher_router.get("/{publisher_id}", response_model=PublisherResponse)
async def retrieve_publisher(publisher_id: str, db: AsyncIOMotorClient = Depends(get_database)):
    service = PublisherService(db)
    return await service.retrieve_publisher(publisher_id)


@publisher_router.put("/{publisher_id}", response_model=PublisherResponse)
async def update_publisher(publisher_id: str, publisher: PublisherUpdate, db: AsyncIOMotorClient = Depends(get_database)):
    service = PublisherService(db)
    return await service.update_publisher(publisher_id, publisher)

