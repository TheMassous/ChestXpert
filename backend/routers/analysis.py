"""
Analysis Router
AI-powered medical image analysis endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from datetime import datetime
import json

from database import get_db
from models import Image, AnalysisResult, Patient, User
from schemas import (
    AnalysisResult as AnalysisResultSchema,
    AnalysisResponse,
    TriageItem,
    PredictionRequest,
    PredictionResponse,
    AnalysisValidation
)
from routers.auth import get_current_user
from services.vision_transformer import VisionTransformerService
from services.ai_report_generator import AIReportGenerator
from services.pdf_generator import MedicalPDFGenerator
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Initialize report generators (lazy loading to handle model download)
ai_generator = None
pdf_generator = MedicalPDFGenerator()

# Initialize ViT service (lazy loading)
vit_service = None

def get_vit_service():
    """Get or create Vision Transformer service"""
    global vit_service
    if vit_service is None:
        vit_service = VisionTransformerService()
    return vit_service


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    patient_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload medical image (X-ray)
    """
    # Verify patient exists
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )
    
    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image"
        )
    
    # Generate unique filename
    upload_dir = os.getenv("UPLOAD_DIR", "../data/uploads")
    os.makedirs(upload_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = os.path.splitext(file.filename)[1]
    filename = f"patient_{patient_id}_{timestamp}{file_extension}"
    filesystem_path = os.path.join(upload_dir, filename)
    url_path = f"/uploads/{filename}"
    
    # Save file
    with open(filesystem_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create database record (store URL path, not filesystem path)
    db_image = Image(
        patient_id=patient_id,
        filepath=url_path,
        original_filename=file.filename
    )
    db.add(db_image)
    db.commit()
    db.refresh(db_image)
    
    return {
        "message": "Image uploaded successfully",
        "image_id": db_image.id,
        "filepath": url_path,
        "patient_name": patient.name
    }


@router.post("/run", response_model=PredictionResponse)
async def run_analysis(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Run AI analysis on uploaded image
    Generates prediction + Grad-CAM heatmap
    """
    # Get image
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found"
        )
    
    # Check if analysis already exists
    existing_analysis = db.query(AnalysisResult).filter(
        AnalysisResult.image_id == image_id
    ).first()
    if existing_analysis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis already exists for this image"
        )
    
    # Get ViT service
    service = get_vit_service()
    
    # Convert URL path to filesystem path
    upload_dir = os.getenv("UPLOAD_DIR", "../data/uploads")
    if image.filepath.startswith("/uploads/"):
        filesystem_path = os.path.join(upload_dir, image.filepath.replace("/uploads/", ""))
    else:
        filesystem_path = image.filepath
    
    # Run prediction with heatmap
    try:
        result = service.predict_with_heatmap(filesystem_path, image_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )
    
    # Priority is already calculated by the ViT service
    priority = result["priority"]
    priority_score = _priority_to_score(priority)
    
    # Extract diseases detected for storage
    diseases_str = ", ".join(result["diseases_detected"])
    
    # Save to database
    db_analysis = AnalysisResult(
        image_id=image_id,
        prediction=result["prediction"],
        confidence=result["confidence"],
        all_probabilities=json.dumps(result["all_probabilities"]),
        priority=priority,
        priority_score=priority_score,
        heatmap_path=result.get("heatmap_path")
    )
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    
    return PredictionResponse(
        prediction=result["prediction"],
        confidence=result["confidence"],
        all_probabilities=result["all_probabilities"],
        priority=priority,
        priority_score=priority_score,
        heatmap_generated=result.get("heatmap_path") is not None,
        message=f"Analysis completed: {diseases_str}"
    )


@router.get("/triage", response_model=List[TriageItem])
def get_triage_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get triage list sorted by priority
    Critical → Urgent → Normal
    """
    results = db.query(
        AnalysisResult.id.label("analysis_id"),
        AnalysisResult.image_id,
        AnalysisResult.prediction,
        AnalysisResult.confidence,
        AnalysisResult.priority,
        AnalysisResult.priority_score,
        AnalysisResult.validated,
        AnalysisResult.validation_status,
        AnalysisResult.created_at,
        Image.filepath.label("thumbnail_path"),
        Patient.id.label("patient_id"),
        Patient.name.label("patient_name")
    ).join(
        Image, AnalysisResult.image_id == Image.id
    ).join(
        Patient, Image.patient_id == Patient.id
    ).order_by(
        AnalysisResult.priority_score.asc(),  # 1 = Critical first
        AnalysisResult.created_at.desc()
    ).all()
    
    return [
        TriageItem(
            analysis_id=r.analysis_id,
            image_id=r.image_id,
            patient_id=r.patient_id,
            patient_name=r.patient_name,
            prediction=r.prediction,
            confidence=r.confidence,
            priority=r.priority,
            priority_score=r.priority_score,
            validated=r.validated,
            validation_status=r.validation_status if hasattr(r, 'validation_status') else 'Pending',
            created_at=r.created_at,
            thumbnail_path=r.thumbnail_path
        )
        for r in results
    ]


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis_details(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed analysis by ID
    """
    result = db.query(
        AnalysisResult.id,
        AnalysisResult.image_id,
        AnalysisResult.prediction,
        AnalysisResult.confidence,
        AnalysisResult.priority,
        AnalysisResult.priority_score,
        AnalysisResult.heatmap_path,
        AnalysisResult.validated,
        AnalysisResult.validation_status,
        AnalysisResult.created_at,
        Image.filepath.label("image_filepath"),
        Patient.name.label("patient_name")
    ).join(
        Image, AnalysisResult.image_id == Image.id
    ).join(
        Patient, Image.patient_id == Patient.id
    ).filter(
        AnalysisResult.id == analysis_id
    ).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    return AnalysisResponse(
        id=result.id,
        image_id=result.image_id,
        patient_name=result.patient_name,
        prediction=result.prediction,
        confidence=result.confidence,
        priority=result.priority,
        priority_score=result.priority_score,
        heatmap_path=result.heatmap_path,
        validated=result.validated,
        validation_status=result.validation_status if hasattr(result, 'validation_status') else 'Pending',
        created_at=result.created_at,
        image_filepath=result.image_filepath
    )


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete analysis result and associated image
    """
    analysis = db.query(AnalysisResult).filter(
        AnalysisResult.id == analysis_id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    # Get image to delete files
    image = db.query(Image).filter(Image.id == analysis.image_id).first()
    
    # Delete analysis
    db.delete(analysis)
    
    # Delete image and files if no other analysis references it
    if image:
        other_analyses = db.query(AnalysisResult).filter(
            AnalysisResult.image_id == image.id,
            AnalysisResult.id != analysis_id
        ).count()
        
        if other_analyses == 0:
            # Delete physical files
            upload_dir = os.getenv("UPLOAD_DIR", "../data/uploads")
            heatmap_dir = os.getenv("HEATMAP_DIR", "../data/heatmaps")
            
            # Convert URL path to filesystem path for image
            if image.filepath.startswith("/uploads/"):
                image_fs_path = os.path.join(upload_dir, image.filepath.replace("/uploads/", ""))
            else:
                image_fs_path = image.filepath
            
            if os.path.exists(image_fs_path):
                os.remove(image_fs_path)
            
            # Convert URL path to filesystem path for heatmap
            if analysis.heatmap_path:
                if analysis.heatmap_path.startswith("/heatmaps/"):
                    heatmap_fs_path = os.path.join(heatmap_dir, analysis.heatmap_path.replace("/heatmaps/", ""))
                else:
                    heatmap_fs_path = analysis.heatmap_path
                
                if os.path.exists(heatmap_fs_path):
                    os.remove(heatmap_fs_path)
            
            # Delete image record
            db.delete(image)
    
    db.commit()
    return None


@router.put("/{analysis_id}/validate", response_model=AnalysisResultSchema)
def validate_analysis(
    analysis_id: int,
    validation: AnalysisValidation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Validate/reject analysis by radiologist
    """
    analysis = db.query(AnalysisResult).filter(
        AnalysisResult.id == analysis_id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    analysis.validated = validation.validated
    analysis.validation_status = "Validated" if validation.validated else "Rejected"
    analysis.validated_by = current_user.id
    analysis.validation_notes = validation.validation_notes
    analysis.validation_date = datetime.utcnow()
    
    db.commit()
    db.refresh(analysis)
    
    return analysis


def _priority_to_score(priority: str) -> int:
    """
    Convert priority string to numeric score for database sorting
    Returns: 1 = Critical, 2 = Urgent, 3 = Normal
    """
    priority_map = {
        "Critical": 1,
        "Urgent": 2,
        "Normal": 3,
        "Validated": 3
    }
    return priority_map.get(priority, 3)


def _determine_priority(prediction: str, confidence: float) -> tuple[str, int]:
    """
    Legacy function - kept for compatibility
    New ViT service calculates priority internally
    """
    # Critical conditions
    # Simplified priority calculation for binary classification
    critical_conditions = ["Pneumonia"]
    
    prediction_lower = prediction.lower()
    
    # Critical: Serious condition with high confidence
    for condition in critical_conditions:
        if condition.lower() in prediction_lower and confidence > 0.7:
            return ("Critical", 1)
    
    # Urgent: Suspicious or medium confidence on serious condition
    if "suspicious" in prediction_lower or (
        any(c.lower() in prediction_lower for c in critical_conditions) and confidence > 0.5
    ):
        return ("Urgent", 2)
    
    # Normal: Everything else
    return ("Normal", 3)


@router.post("/{analysis_id}/generate-report")
async def generate_medical_report(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate AI-powered PDF medical report for an analysis
    Uses local BioGPT-Large model for report text generation
    """
    global ai_generator
    
    # Initialize AI generator on first use (lazy loading due to model download)
    if ai_generator is None:
        ai_generator = AIReportGenerator()
    
    # Fetch analysis with patient and images
    analysis = db.query(AnalysisResult).filter(
        AnalysisResult.id == analysis_id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    # Get image and patient through relationships
    if not analysis.image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found for this analysis"
        )
    
    patient = analysis.image.patient
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )
    
    # Prepare data for report generation
    # Calculate age from birth_date if available
    age = None
    if patient.birth_date:
        from datetime import datetime
        today = datetime.utcnow()
        age = today.year - patient.birth_date.year - ((today.month, today.day) < (patient.birth_date.month, patient.birth_date.day))
    
    patient_data = {
        "name": patient.name,
        "age": age,
        "gender": "Not specified",  # Patient model doesn't have gender field
        "medical_record_number": f"MRN-{patient.id:06d}"  # Generate from patient ID
    }
    
    analysis_data = {
        "prediction": analysis.prediction,
        "confidence": analysis.confidence,
        "priority_level": analysis.priority,  # Use 'priority' not 'priority_level'
        "validation_status": analysis.validation_status or "Pending",
        "created_at": analysis.created_at,
        "heatmap_path": analysis.heatmap_path
    }
    
    # Get X-ray image path
    xray_path = analysis.image.filepath.replace("/uploads/", "../data/uploads/")
    heatmap_path = analysis.heatmap_path.replace("/heatmaps/", "../data/heatmaps/") if analysis.heatmap_path else None
    
    try:
        # Generate AI report text (synchronous call)
        report_text = ai_generator.generate_medical_report(
            patient_data=patient_data,
            analysis_data=analysis_data
        )
        
        # Create PDF report (parameter name is ai_report, not report_text)
        pdf_path = pdf_generator.create_report(
            patient_data=patient_data,
            analysis_data=analysis_data,
            ai_report=report_text,
            xray_path=xray_path,
            heatmap_path=heatmap_path
        )
        
        # Extract just the filename and create URL path
        pdf_filename = os.path.basename(pdf_path)
        pdf_url = f"/reports/{pdf_filename}"
        
        return {
            "success": True,
            "message": "Medical report generated successfully",
            "report_url": pdf_url,
            "filename": pdf_filename
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}"
        )
