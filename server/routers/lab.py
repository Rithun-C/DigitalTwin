from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from typing import Annotated
from pydantic import BaseModel
from ..models import Lab
from starlette import status

router = APIRouter(
    prefix='/lab',
    tags=['lab']
)
db_dependency = Annotated[Session, Depends(get_db)]

class LabRequest(BaseModel):
    name : str

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_lab(lab : LabRequest, db: db_dependency):
    try:
        new_lab = Lab(**lab.model_dump())
        db.add(new_lab)
        db.commit()
        db.refresh(new_lab)
        return {
            "message": "Lab created successfully",
            "lab_id": new_lab.id,
            "name": new_lab.name,
            "created_at": new_lab.created_at
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating lab: {str(e)}"
        )

@router.get("/", status_code=status.HTTP_200_OK)
async def get_labs(db: db_dependency):
    try:
        labs = db.query(Lab).all()
        return labs if labs else []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving labs: {str(e)}"
        )