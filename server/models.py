from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .db import Base

class Lab(Base):
    __tablename__ = "lab"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    vitals = relationship("Lab_Vitals", back_populates="lab")
    anomalies = relationship("EnvironmentAnomaly", back_populates="lab")
    containers = relationship("Container", back_populates="lab")

class Lab_Vitals(Base):
    __tablename__ = "lab_vitals"
    id = Column(Integer, primary_key=True, index=True)
    lab_id = Column(Integer, ForeignKey('lab.id'), index=True, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    lab = relationship("Lab", back_populates="vitals")

class EnvironmentAnomaly(Base):
    __tablename__ = "environment_anomaly"
    anomaly_id = Column(Integer, primary_key = True, index = True)
    temperature = Column(Float, nullable=False)
    median_temperature = Column(Float, nullable=False)
    minimum_temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    median_humidity = Column(Float, nullable=False)
    minimum_humidity = Column(Float, nullable=False)
    cause = Column(String, nullable=False)
    lab_id = Column(Integer, ForeignKey('lab.id'), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    lab = relationship("Lab", back_populates="anomalies")

class Container(Base):
    __tablename__ = "container"
    id = Column(Integer, primary_key=True, index=True)
    lab_id = Column(Integer, ForeignKey('lab.id'), nullable=False, index=True)
    name = Column(String, nullable=False)  
    container_type = Column(String, nullable=False)
    height_cm = Column(Float, nullable=False)
    sensor_offset_cm = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    lab = relationship("Lab", back_populates="containers")
    liquid_levels = relationship("LiquidLevel", back_populates="container")

class LiquidLevel(Base):
    __tablename__ = "liquid_level"
    id = Column(Integer, primary_key=True, index=True)
    container_id = Column(Integer, ForeignKey('container.id'), nullable=False, index=True)
    distance_cm = Column(Float, nullable=False)
    level_percent = Column(Float, nullable=False)
    is_low_level = Column(Integer, default=0)  # 0 = normal, 1 = low level alert
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    container = relationship("Container", back_populates="liquid_levels")