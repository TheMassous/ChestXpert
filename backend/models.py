"""
SQLAlchemy Database Models
ChestXpert - Privacy-First
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    """
    User model for radiologists and medical staff
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default="radiologist")  # radiologist, admin, doctor
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    validated_analyses = relationship("AnalysisResult", back_populates="validator")


class Patient(Base):
    """
    Patient information model
    """
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    birth_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    images = relationship("Image", back_populates="patient", cascade="all, delete-orphan")


class Image(Base):
    """
    Medical image (X-ray) model
    """
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    filepath = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=True)
    upload_date = Column(DateTime, default=datetime.utcnow)
    image_type = Column(String(50), default="chest_xray")  # chest_xray, ct_scan, etc.

    # Relationships
    patient = relationship("Patient", back_populates="images")
    analysis = relationship("AnalysisResult", back_populates="image", uselist=False, cascade="all, delete-orphan")


class AnalysisResult(Base):
    """
    AI Analysis results with Grad-CAM heatmap
    """
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=False)
    
    # Prediction results
    prediction = Column(String(100), nullable=False)  # Normal, Suspicious, Pneumonie, etc.
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    all_probabilities = Column(Text, nullable=True)  # JSON string of all class probabilities
    
    # Priority level
    priority = Column(String(50), nullable=False)  # Critical, Urgent, Normal
    priority_score = Column(Integer, nullable=False)  # 1 (Critical) to 3 (Normal)
    
    # Grad-CAM heatmap
    heatmap_path = Column(String(500), nullable=True)
    
    # Validation
    validated = Column(Boolean, default=False)  # Deprecated - kept for compatibility
    validation_status = Column(String(50), default="Pending")  # Pending, Validated, Rejected
    validated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    validation_notes = Column(Text, nullable=True)
    validation_date = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    image = relationship("Image", back_populates="analysis")
    validator = relationship("User", back_populates="validated_analyses")
