"""
Vision Transformer Service
Binary chest X-ray classification: Normal vs Pneumonia
Using nickmuchi/vit-finetuned-chest-xray-pneumonia model
"""
import torch
import torch.nn.functional as F
from transformers import ViTForImageClassification, ViTImageProcessor
from PIL import Image
import numpy as np
import os
from typing import Dict, Tuple
from dotenv import load_dotenv
import logging

from services.gradcam import GradCAMService

load_dotenv()
logger = logging.getLogger(__name__)


class VisionTransformerService:
    """
    Vision Transformer service for chest X-ray analysis
    Binary classification: Normal vs Pneumonia
    """
    
    def __init__(self):
        """Initialize Vision Transformer model"""
        # Model configuration
        self.model_name = "nickmuchi/vit-finetuned-chest-xray-pneumonia"
        
        # Device setup
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        if self.device.type == 'cpu':
            print("Running on CPU (CUDA not available)")
        else:
            print(f"Running on GPU: {torch.cuda.get_device_name(0)}")
        
        # Load model
        print(f"🔧 Initializing Vision Transformer...")
        print(f"📦 Model: {self.model_name}")
        print(f"🎮 Device: {self.device}")
        
        from transformers import AutoImageProcessor, AutoModelForImageClassification
        self.processor = AutoImageProcessor.from_pretrained(self.model_name)
        self.model = AutoModelForImageClassification.from_pretrained(
            self.model_name,
            attn_implementation="eager"
        )
        self.model.to(self.device)
        self.model.eval()
        
        # Binary classification: Normal vs Pneumonia
        self.class_labels = ['Normal', 'Pneumonia']
        
        # Initialize Grad-CAM service
        self.gradcam_service = GradCAMService(self.model, self.device)
        
        print(f"Model loaded successfully")
        print(f"Classes: {self.class_labels}")
        
    def preprocess_image(self, image_path: str) -> Tuple[torch.Tensor, Image.Image]:
        """
        Preprocess image for ViT
        Returns: (tensor, original_image)
        """
        # Load image
        image = Image.open(image_path).convert("RGB")
        
        # Process with ViT processor
        inputs = self.processor(images=image, return_tensors="pt")
        pixel_values = inputs["pixel_values"].to(self.device)
        
        return pixel_values, image
    
    def predict(self, image_path: str) -> Dict:
        """
        Predict disease from chest X-ray image
        
        Returns:
            Dict with prediction, confidence, all probabilities, priority
        """
        try:
            # Preprocess image
            pixel_values, _ = self.preprocess_image(image_path)
            
            # Get predictions
            with torch.no_grad():
                outputs = self.model(pixel_values)
                logits = outputs.logits
            
            # Get probabilities
            probabilities = F.softmax(logits, dim=-1)[0]
            probs_np = probabilities.cpu().numpy()
            
            # Create probability dict
            all_probs = {label: float(prob) for label, prob in zip(self.class_labels, probs_np)}
            
            # Get top prediction
            predicted_idx = torch.argmax(probabilities).item()
            prediction = self.class_labels[predicted_idx]
            confidence = float(probs_np[predicted_idx])
            
            # Log probabilities
            logger.info("\n=== PREDICTION RESULTS ===")
            sorted_probs = sorted(all_probs.items(), key=lambda x: x[1], reverse=True)
            for disease, prob in sorted_probs:
                if prob > 0.10:  # Show diseases > 10%
                    logger.info(f"  {disease}: {prob:.1%}")
            logger.info(f"\n🎯 Predicted: {prediction} ({confidence:.1%})")
            logger.info("=========================\n")
            
            # Calculate priority
            priority = self._calculate_priority(prediction, confidence)
            
            # Get diseases above threshold (for display)
            diseases_detected = [disease for disease, prob in all_probs.items() if prob > 0.20]
            if not diseases_detected:
                diseases_detected = [prediction]
            
            # Create predictions list
            predictions_list = [
                {"label": disease, "prob": float(prob)}
                for disease, prob in sorted_probs[:5]  # Top 5
            ]
            
            return {
                'prediction': prediction,
                'confidence': confidence,
                'all_probabilities': all_probs,
                'predictions': predictions_list,
                'diseases_detected': diseases_detected,
                'priority': priority,
                'predicted_class_idx': predicted_idx
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            raise
    
    def _calculate_priority(self, prediction: str, confidence: float) -> str:
        """Calculate triage priority based on prediction and confidence"""
        # Pneumonia detected
        if "pneumonia" in prediction.lower():
            if confidence > 0.70:
                logger.info(f"Critical: {prediction} ({confidence:.1%})")
                return "Critical"
            elif confidence > 0.50:
                logger.info(f"Urgent: {prediction} ({confidence:.1%})")
                return "Urgent"
            else:
                logger.info(f"Urgent: {prediction} ({confidence:.1%})")
                return "Urgent"
        
        # Normal cases
        if "normal" in prediction.lower():
            logger.info(f"Normal: {prediction} ({confidence:.1%})")
            return "Normal"
        
        # Default
        return "Normal"
    
    def predict_with_heatmap(self, image_path: str, image_id: int) -> Dict:
        """
        Run prediction and generate Grad-CAM heatmap
        Returns: prediction results + heatmap path
        """
        # Get prediction
        result = self.predict(image_path)
        
        # Generate Grad-CAM heatmap
        try:
            heatmap_path = self.gradcam_service.generate_heatmap(
                image_path,
                result["predicted_class_idx"],
                image_id
            )
            result["heatmap_path"] = heatmap_path
        except Exception as e:
            print(f"⚠️ Grad-CAM generation failed: {e}")
            result["heatmap_path"] = None
        
        return result
    
    def export_to_onnx(self, output_path: str = "models/vit_model.onnx"):
        """
        Export model to ONNX format for production deployment
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Create dummy input
        dummy_input = torch.randn(1, 3, self.image_size, self.image_size).to(self.device)
        
        # Export
        torch.onnx.export(
            self.model,
            dummy_input,
            output_path,
            export_params=True,
            opset_version=14,
            do_constant_folding=True,
            input_names=["pixel_values"],
            output_names=["logits"],
            dynamic_axes={
                "pixel_values": {0: "batch_size"},
                "logits": {0: "batch_size"}
            }
        )
        
        print(f"Model exported to ONNX: {output_path}")
        return output_path


if __name__ == "__main__":
    # Test the service
    service = VisionTransformerService()
    print("🧪 ViT Service initialized for testing")
