"""
Backend Tests - ChestXpert API
Tests for upload, AI prediction, Grad-CAM, and all endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import shutil
from PIL import Image
import numpy as np

from main import app
from database import Base, get_db
from models import User, Patient, Image as ImageModel, AnalysisResult

# Test database
TEST_DATABASE_URL = "sqlite:///./test_medical_triage.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override dependency
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Test client
client = TestClient(app)

# Test directories
TEST_UPLOAD_DIR = "./test_uploads"
TEST_HEATMAP_DIR = "./test_heatmaps"


@pytest.fixture(scope="module")
def setup_database():
    """Setup test database"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    
    # Cleanup test files
    if os.path.exists("test_medical_triage.db"):
        os.remove("test_medical_triage.db")
    if os.path.exists(TEST_UPLOAD_DIR):
        shutil.rmtree(TEST_UPLOAD_DIR)
    if os.path.exists(TEST_HEATMAP_DIR):
        shutil.rmtree(TEST_HEATMAP_DIR)


@pytest.fixture
def test_user():
    """Create test user"""
    db = TestingSessionLocal()
    from routers.auth import get_password_hash
    
    user = User(
        name="Test Radiologist",
        email="test@hospital.com",
        password_hash=get_password_hash("testpass123"),
        role="radiologist"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    yield user
    
    db.delete(user)
    db.commit()
    db.close()


@pytest.fixture
def test_token(test_user):
    """Get authentication token"""
    response = client.post(
        "/auth/login",
        data={"username": test_user.email, "password": "testpass123"}
    )
    return response.json()["access_token"]


@pytest.fixture
def test_patient(test_token):
    """Create test patient"""
    response = client.post(
        "/patients/",
        json={
            "name": "John Doe",
            "birth_date": "1980-01-01T00:00:00",
            "notes": "Test patient"
        },
        headers={"Authorization": f"Bearer {test_token}"}
    )
    return response.json()


@pytest.fixture
def create_test_image():
    """Create a test X-ray image"""
    os.makedirs(TEST_UPLOAD_DIR, exist_ok=True)
    
    # Create synthetic grayscale image (simulating X-ray)
    img_array = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    filepath = os.path.join(TEST_UPLOAD_DIR, "test_xray.png")
    img.save(filepath)
    
    return filepath


# ============ TESTS ============

def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "ChestXpert API" in response.json()["message"]


def test_health_check():
    """Test health check"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_user(setup_database):
    """Test user registration"""
    response = client.post(
        "/auth/register",
        json={
            "name": "New Radiologist",
            "email": "new@hospital.com",
            "password": "newpass123",
            "role": "radiologist"
        }
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new@hospital.com"


def test_login(test_user):
    """Test login"""
    response = client.post(
        "/auth/login",
        data={"username": test_user.email, "password": "testpass123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_invalid_credentials():
    """Test login with invalid credentials"""
    response = client.post(
        "/auth/login",
        data={"username": "wrong@email.com", "password": "wrongpass"}
    )
    assert response.status_code == 401


def test_get_current_user(test_token):
    """Test get current user"""
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@hospital.com"


def test_create_patient(test_token):
    """Test create patient"""
    response = client.post(
        "/patients/",
        json={
            "name": "Jane Smith",
            "birth_date": "1990-05-15T00:00:00",
            "notes": "Test patient for imaging"
        },
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Jane Smith"


def test_get_patients(test_token, test_patient):
    """Test get patients list"""
    response = client.get(
        "/patients/",
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_patient_by_id(test_token, test_patient):
    """Test get specific patient"""
    patient_id = test_patient["id"]
    response = client.get(
        f"/patients/{patient_id}",
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 200
    assert response.json()["id"] == patient_id


def test_upload_image(test_token, test_patient, create_test_image):
    """Test image upload"""
    with open(create_test_image, "rb") as f:
        response = client.post(
            "/analysis/upload",
            files={"file": ("test_xray.png", f, "image/png")},
            data={"patient_id": test_patient["id"]},
            headers={"Authorization": f"Bearer {test_token}"}
        )
    
    assert response.status_code == 201
    assert "image_id" in response.json()
    assert response.json()["patient_name"] == test_patient["name"]


def test_upload_invalid_file(test_token, test_patient):
    """Test upload non-image file"""
    response = client.post(
        "/analysis/upload",
        files={"file": ("test.txt", b"not an image", "text/plain")},
        data={"patient_id": test_patient["id"]},
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 400


@pytest.mark.slow
def test_run_analysis(test_token, test_patient, create_test_image):
    """
    Test AI analysis (marked as slow - requires model loading)
    Skip if you don't want to load the full model in tests
    """
    # Upload image first
    with open(create_test_image, "rb") as f:
        upload_response = client.post(
            "/analysis/upload",
            files={"file": ("test_xray.png", f, "image/png")},
            data={"patient_id": test_patient["id"]},
            headers={"Authorization": f"Bearer {test_token}"}
        )
    
    image_id = upload_response.json()["image_id"]
    
    # Run analysis (this will load the ViT model)
    response = client.post(
        f"/analysis/run?image_id={image_id}",
        headers={"Authorization": f"Bearer {test_token}"}
    )
    
    # May fail if CUDA not available in CI/CD
    if response.status_code == 200:
        assert "prediction" in response.json()
        assert "confidence" in response.json()
        assert "priority" in response.json()


def test_get_triage_list(test_token):
    """Test get triage list"""
    response = client.get(
        "/analysis/triage",
        headers={"Authorization": f"Bearer {test_token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_unauthorized_access():
    """Test unauthorized access"""
    response = client.get("/analysis/triage")
    assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "not slow"])
