"""
Pydantic Schemas for Request/Response validation
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict
from datetime import datetime


# ============ USER SCHEMAS ============

class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: str = "radiologist"


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class User(UserBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


# ============ PATIENT SCHEMAS ============

class PatientBase(BaseModel):
    name: str
    birth_date: Optional[datetime] = None
    notes: Optional[str] = None


class PatientCreate(PatientBase):
    pass


class Patient(PatientBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


# ============ IMAGE SCHEMAS ============

class ImageBase(BaseModel):
    patient_id: int
    image_type: str = "chest_xray"


class ImageCreate(ImageBase):
    filepath: str
    original_filename: Optional[str] = None


class Image(ImageBase):
    id: int
    filepath: str
    original_filename: Optional[str]
    upload_date: datetime

    class Config:
        orm_mode = True


# ============ ANALYSIS SCHEMAS ============

class AnalysisResultBase(BaseModel):
    image_id: int


class AnalysisResultCreate(AnalysisResultBase):
    prediction: str
    confidence: float
    all_probabilities: Optional[str] = None
    priority: str
    priority_score: int
    heatmap_path: Optional[str] = None


class AnalysisResult(AnalysisResultBase):
    id: int
    prediction: str
    confidence: float
    all_probabilities: Optional[str]
    priority: str
    priority_score: int
    heatmap_path: Optional[str]
    validated: bool
    validated_by: Optional[int]
    validation_notes: Optional[str]
    validation_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class AnalysisValidation(BaseModel):
    validated: bool
    validation_notes: Optional[str] = None


class AnalysisResponse(BaseModel):
    """
    Complete analysis response with image and patient data
    """
    id: int
    image_id: int
    patient_name: str
    prediction: str
    confidence: float
    priority: str
    priority_score: int
    heatmap_path: Optional[str]
    validated: bool
    validation_status: Optional[str] = "Pending"
    created_at: datetime
    image_filepath: str


# ============ TRIAGE SCHEMAS ============

class TriageItem(BaseModel):
    """
    Triage dashboard item
    """
    analysis_id: int
    image_id: int
    patient_id: int
    patient_name: str
    prediction: str
    confidence: float
    priority: str
    priority_score: int
    validated: bool
    validation_status: Optional[str] = "Pending"
    created_at: datetime
    thumbnail_path: str

    class Config:
        orm_mode = True


# ============ PREDICTION SCHEMAS ============

class PredictionRequest(BaseModel):
    image_id: int


class PredictionResponse(BaseModel):
    prediction: str
    confidence: float
    all_probabilities: Dict[str, float]
    priority: str
    priority_score: int
    heatmap_generated: bool
    message: str
