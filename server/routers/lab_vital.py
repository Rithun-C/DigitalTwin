from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from typing import Annotated
from ..models import Lab_Vitals
from starlette import status

router = APIRouter(
    prefix='/vitals',
    tags=['vitals']
)
db_dependency = Annotated[Session, Depends(get_db)]

class Lab_Vitals_Request(BaseModel):
    lab_id : int
    temperature : float
    humidity : float

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_vital_reading(vital : Lab_Vitals_Request, db: db_dependency):
    try:
        new_vital = Lab_Vitals(**vital.model_dump())
        db.add(new_vital)
        db.commit()
        db.refresh(new_vital)
        return {
            "message": "Vital reading recorded successfully",
            "vital_id": new_vital.id,
            "lab_id": new_vital.lab_id,
            "temperature": new_vital.temperature,
            "humidity": new_vital.humidity,
            "timestamp": new_vital.timestamp
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating vital reading: {str(e)}"
        )

@router.get("/", status_code=status.HTTP_200_OK)
async def get_vital_readings(db: db_dependency):
    try:
        vitals = db.query(Lab_Vitals).all()
        return vitals if vitals else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving vital readings: {str(e)}"
        )

@router.get("/lab/{lab_id}", status_code=status.HTTP_200_OK)
async def get_lab_vitals(lab_id: int, db: db_dependency):
    try:
        vitals = db.query(Lab_Vitals).filter(Lab_Vitals.lab_id == lab_id).all()
        return vitals if vitals else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving vitals for lab {lab_id}: {str(e)}"
        )