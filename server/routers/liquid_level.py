from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from typing import Annotated, List
from pydantic import BaseModel
from ..models import Container, LiquidLevel
from starlette import status
from datetime import datetime

router = APIRouter(
    prefix='/liquid',
    tags=['liquid_level']
)
db_dependency = Annotated[Session, Depends(get_db)]

class ContainerRequest(BaseModel):
    lab_id: int
    name: str
    container_type: str 
    height_cm: float
    sensor_offset_cm: float = 0.0

class LiquidLevelRequest(BaseModel):
    container_id: int
    distance_cm: float

class LiquidLevelResponse(BaseModel):
    id: int
    container_id: int
    distance_cm: float
    level_percent: float
    is_low_level: int
    timestamp: datetime

class NotificationResponse(BaseModel):
    container_id: int
    container_name: str
    level_percent: float
    message: str
    timestamp: datetime

# Container management endpoints
@router.post("/container", status_code=status.HTTP_201_CREATED)
async def create_container(container: ContainerRequest, db: db_dependency):
    """Create a new container/tube for liquid level monitoring"""
    try:
        new_container = Container(**container.model_dump())
        db.add(new_container)
        db.commit()
        db.refresh(new_container)
        return {
            "message": "Container created successfully",
            "container_id": new_container.id,
            "name": new_container.name,
            "type": new_container.container_type
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating container: {str(e)}"
        )

@router.get("/container/{lab_id}", status_code=status.HTTP_200_OK)
async def get_containers_by_lab(lab_id: int, db: db_dependency):
    """Get all containers for a specific lab"""
    try:
        containers = db.query(Container).filter(Container.lab_id == lab_id).all()
        return containers if containers else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving containers: {str(e)}"
        )

# Liquid level tracking endpoints
@router.post("/level", status_code=status.HTTP_201_CREATED)
async def record_liquid_level(level_data: LiquidLevelRequest, db: db_dependency):
    """Record a new liquid level measurement"""
    try:
        # Get container info for calculations
        container = db.query(Container).filter(Container.id == level_data.container_id).first()
        if not container:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container not found"
            )

        # Calculate level percentage (similar to ultra_sonic.py logic)
        effective_height = container.height_cm - (level_data.distance_cm - container.sensor_offset_cm)
        level_cm = max(0.0, min(container.height_cm, effective_height))
        level_percent = round(100.0 * level_cm / container.height_cm, 1)

        # Check if level is low (less than 90%)
        is_low_level = 1 if level_percent < 90.0 else 0

        new_level = LiquidLevel(
            container_id=level_data.container_id,
            distance_cm=level_data.distance_cm,
            level_percent=level_percent,
            is_low_level=is_low_level
        )

        db.add(new_level)
        db.commit()
        db.refresh(new_level)

        return {
            "message": "Liquid level recorded successfully",
            "level_id": new_level.id,
            "container_id": new_level.container_id,
            "distance_cm": new_level.distance_cm,
            "level_percent": new_level.level_percent,
            "is_low_level": bool(new_level.is_low_level),
            "timestamp": new_level.timestamp
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error recording liquid level: {str(e)}"
        )

@router.get("/level/{container_id}", status_code=status.HTTP_200_OK)
async def get_liquid_levels(container_id: int, db: db_dependency, limit: int = 50):
    """Get recent liquid level measurements for a container"""
    try:
        levels = (db.query(LiquidLevel)
                 .filter(LiquidLevel.container_id == container_id)
                 .order_by(LiquidLevel.timestamp.desc())
                 .limit(limit)
                 .all())
        return levels if levels else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving liquid levels: {str(e)}"
        )

@router.get("/level/{container_id}/latest", status_code=status.HTTP_200_OK)
async def get_latest_liquid_level(container_id: int, db: db_dependency):
    """Get the most recent liquid level measurement for a container"""
    try:
        latest_level = (db.query(LiquidLevel)
                       .filter(LiquidLevel.container_id == container_id)
                       .order_by(LiquidLevel.timestamp.desc())
                       .first())

        if not latest_level:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No liquid level data found for this container"
            )

        return latest_level
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving latest liquid level: {str(e)}"
        )

# Notification endpoints
@router.get("/notifications/low-level", status_code=status.HTTP_200_OK)
async def get_low_level_notifications(db: db_dependency):
    """Get all containers with low liquid levels (< 90%)"""
    try:
        # Get latest level for each container that's below 90%
        from sqlalchemy import func

        subquery = (db.query(
            LiquidLevel.container_id,
            func.max(LiquidLevel.timestamp).label('max_timestamp')
        ).group_by(LiquidLevel.container_id).subquery())

        low_levels = (db.query(LiquidLevel, Container)
                     .join(Container, LiquidLevel.container_id == Container.id)
                     .join(subquery,
                           (LiquidLevel.container_id == subquery.c.container_id) &
                           (LiquidLevel.timestamp == subquery.c.max_timestamp))
                     .filter(LiquidLevel.is_low_level == 1)
                     .all())

        notifications = []
        for level, container in low_levels:
            notifications.append({
                "container_id": container.id,
                "container_name": container.name,
                "container_type": container.container_type,
                "level_percent": level.level_percent,
                "message": f"Low liquid level alert: {container.name} is at {level.level_percent}% - needs refill",
                "timestamp": level.timestamp
            })

        return notifications
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving low level notifications: {str(e)}"
        )

@router.get("/notifications/low-level/{lab_id}", status_code=status.HTTP_200_OK)
async def get_lab_low_level_notifications(lab_id: int, db: db_dependency):
    """Get low liquid level notifications for a specific lab"""
    try:
        from sqlalchemy import func

        subquery = (db.query(
            LiquidLevel.container_id,
            func.max(LiquidLevel.timestamp).label('max_timestamp')
        ).group_by(LiquidLevel.container_id).subquery())

        low_levels = (db.query(LiquidLevel, Container)
                     .join(Container, LiquidLevel.container_id == Container.id)
                     .join(subquery,
                           (LiquidLevel.container_id == subquery.c.container_id) &
                           (LiquidLevel.timestamp == subquery.c.max_timestamp))
                     .filter(LiquidLevel.is_low_level == 1)
                     .filter(Container.lab_id == lab_id)
                     .all())

        notifications = []
        for level, container in low_levels:
            notifications.append({
                "container_id": container.id,
                "container_name": container.name,
                "container_type": container.container_type,
                "level_percent": level.level_percent,
                "message": f"Low liquid level alert: {container.name} is at {level.level_percent}% - needs refill",
                "timestamp": level.timestamp
            })

        return notifications
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving lab low level notifications: {str(e)}"
        )