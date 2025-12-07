"""
FastAPI Main Application
Medical Triage System - Vision Transformer
Privacy-First Architecture
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import routers
from routers import auth, analysis, patient

# Import database initialization
from database import init_db

# Create FastAPI app
app = FastAPI(
    title="ChestXpert API",
    description="AI-Powered Vision Transformer for Medical Image Analysis - Privacy-First",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static directories for uploaded images and heatmaps
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "../data/uploads")
HEATMAP_DIR = os.getenv("HEATMAP_DIR", "../data/heatmaps")
REPORTS_DIR = "../data/reports"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(HEATMAP_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/heatmaps", StaticFiles(directory=HEATMAP_DIR), name="heatmaps")
app.mount("/reports", StaticFiles(directory=REPORTS_DIR), name="reports")

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(analysis.router, prefix="/analysis", tags=["Analysis"])
app.include_router(patient.router, prefix="/patients", tags=["Patients"])


@app.on_event("startup")
async def startup_event():
    """
    Initialize database on startup
    """
    init_db()
    print("🚀 ChestXpert API Started")
    print(f"📁 Upload Directory: {UPLOAD_DIR}")
    print(f"🔥 Heatmap Directory: {HEATMAP_DIR}")
    print("🔒 Privacy Mode: All data stored locally")


@app.get("/")
async def root():
    """
    Root endpoint - API health check
    """
    return {
        "message": "ChestXpert API",
        "version": "1.0.0",
        "status": "online",
        "privacy": "All data processed locally - No cloud transfer",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    import torch
    
    return {
        "status": "healthy",
        "cuda_available": torch.cuda.is_available(),
        "cuda_device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "database": "connected"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
