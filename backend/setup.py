"""
Setup Script - Initialize ChestXpert System
Run this after first installation
"""
import os
import sys
from pathlib import Path

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def check_python_version():
    """Check Python version"""
    print_header("Checking Python Version")
    version = sys.version_info
    print(f"Python {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print("❌ Python 3.10+ required!")
        return False
    print("✅ Python version OK")
    return True

def check_cuda():
    """Check CUDA availability"""
    print_header("Checking CUDA/GPU")
    try:
        import torch
        if torch.cuda.is_available():
            print(f"✅ CUDA Available: {torch.cuda.get_device_name(0)}")
            print(f"   GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
        else:
            print("⚠️  CUDA not available - will use CPU (slower)")
    except ImportError:
        print("⚠️  PyTorch not installed yet")

def create_directories():
    """Create required directories"""
    print_header("Creating Directories")
    
    dirs = [
        "../data/uploads",
        "../data/heatmaps",
        "models",
    ]
    
    for dir_path in dirs:
        path = Path(dir_path)
        path.mkdir(parents=True, exist_ok=True)
        print(f"✅ Created: {dir_path}")

def init_database():
    """Initialize database"""
    print_header("Initializing Database")
    
    try:
        from database import init_db
        init_db()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")

def create_sample_user():
    """Create sample user"""
    print_header("Creating Sample User")
    
    try:
        from sqlalchemy.orm import Session
        from database import SessionLocal
        from models import User
        from routers.auth import get_password_hash
        
        db = SessionLocal()
        
        # Check if user already exists
        existing = db.query(User).filter(User.email == "doctor@hospital.com").first()
        if existing:
            print("ℹ️  Sample user already exists")
            db.close()
            return
        
        # Create sample user
        user = User(
            name="Dr. Sample",
            email="doctor@hospital.com",
            password_hash=get_password_hash("secure123"),
            role="radiologist"
        )
        db.add(user)
        db.commit()
        
        print("✅ Sample user created:")
        print("   Email: doctor@hospital.com")
        print("   Password: secure123")
        
        db.close()
    except Exception as e:
        print(f"❌ Failed to create sample user: {e}")

def check_env_file():
    """Check if .env file exists"""
    print_header("Checking Environment File")
    
    if os.path.exists(".env"):
        print("✅ .env file exists")
    else:
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("✅ Created .env from .env.example")
        else:
            print("⚠️  .env file not found!")

def print_next_steps():
    """Print next steps"""
    print_header("Setup Complete!")
    
    print("\n🎉 ChestXpert System is ready!\n")
    print("📝 Next Steps:\n")
    print("1. Start Backend Server:")
    print("   uvicorn main:app --reload\n")
    print("2. Start Frontend (in new terminal):")
    print("   cd ../frontend")
    print("   npm install")
    print("   npm run dev\n")
    print("3. Open Browser:")
    print("   http://localhost:5173\n")
    print("4. Login with:")
    print("   Email: doctor@hospital.com")
    print("   Password: secure123\n")
    print("📚 Documentation:")
    print("   - README.md - Full documentation")
    print("   - QUICKSTART.md - Quick start guide")
    print("   - ARCHITECTURE.md - System architecture\n")
    print("🔒 Privacy Notice:")
    print("   All data is processed locally. No cloud transfer.\n")

def main():
    """Main setup function"""
    print_header("ChestXpert - Setup")
    print("Privacy-First AI Medical Image Analysis System")
    
    # Run setup steps
    if not check_python_version():
        sys.exit(1)
    
    check_cuda()
    create_directories()
    check_env_file()
    init_database()
    create_sample_user()
    print_next_steps()

if __name__ == "__main__":
    main()
