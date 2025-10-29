from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from typing import Annotated
from pydantic import BaseModel
from ..models import EnvironmentAnomaly
from starlette import status

router = APIRouter(
    prefix='/anomaly',
    tags=['anomaly']
)
db_dependency = Annotated[Session, Depends(get_db)]

class EnvironmentAnomalyRequest(BaseModel):
    temperature : float
    median_temperature : float
    minimum_temperature : float
    humidity : float
    median_humidity : float
    minimum_humidity : float
    cause : str
    lab_id : int

@router.post('/', status_code=status.HTTP_201_CREATED)
async def create_anomaly(db : db_dependency, anomaly : EnvironmentAnomalyRequest):
    try:
        anomaly_record = EnvironmentAnomaly(**anomaly.model_dump())
        db.add(anomaly_record)
        db.commit()
        db.refresh(anomaly_record)
        return {
            "message": "Anomaly recorded successfully",
            "anomaly_id": anomaly_record.anomaly_id,
            "timestamp": anomaly_record.timestamp
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating anomaly: {str(e)}"
        )

@router.get('/', status_code=status.HTTP_200_OK)
async def get_anomalies(db : db_dependency):
    try:
        data = db.query(EnvironmentAnomaly).all()
        return data if data else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving anomalies: {str(e)}"
        )

