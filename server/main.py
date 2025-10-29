from fastapi import FastAPI
from .db import engine
from .models import Base
from .routers import lab, lab_vital, anomaly, liquid_level

app = FastAPI()
Base.metadata.create_all(bind=engine)

app.include_router(lab.router)
app.include_router(lab_vital.router)
app.include_router(anomaly.router)
app.include_router(liquid_level.router)
