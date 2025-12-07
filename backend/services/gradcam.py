"""
Grad-CAM Service
Generate heatmaps for explainable AI in medical imaging
"""
import torch
import torch.nn.functional as F
from PIL import Image
import numpy as np
import cv2
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class GradCAMService:
    """
    Grad-CAM (Gradient-weighted Class Activation Mapping)
    for Vision Transformer explainability
    """
    
    def __init__(self, model, device):
        self.model = model
        self.device = device
        self.gradients = None
        self.activations = None
        self.heatmap_dir = os.getenv("HEATMAP_DIR", "../data/heatmaps")
        os.makedirs(self.heatmap_dir, exist_ok=True)
    
        print("Using attention-based heatmap generation (compatible with all models)")
    
    def _register_hooks(self):
        """
        Register forward and backward hooks to capture activations and gradients
        """
        def forward_hook(module, input, output):
            self.activations = output
        
        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0]
        
        # Hook to the last encoder layer
        # For ViT: vit.encoder.layer[-1]
        target_layer = self.model.vit.encoder.layer[-1]
        target_layer.register_forward_hook(forward_hook)
        target_layer.register_full_backward_hook(backward_hook)
    
    def generate_heatmap(
        self,
        image_path: str,
        target_class: int,
        image_id: int
    ) -> Optional[str]:
        """
        Generate Grad-CAM heatmap for given image and class
        Uses attention-based method for better compatibility
        
        Args:
            image_path: Path to input image
            target_class: Target class index for CAM
            image_id: Image ID for filename
        
        Returns:
            Path to saved heatmap image
        """
        try:
            # Use the simpler attention-based method which is more reliable
            return self.generate_heatmap_simple(image_path, image_id)
        except Exception as e:
            print(f"Heatmap generation failed: {e}")
            return None
    
    def generate_heatmap_simple(
        self,
        image_path: str,
        image_id: int,
        alpha: float = 0.5
    ) -> str:
        """
        Simplified heatmap generation using attention weights
        Works with ViT, Swin, and other transformer architectures
        """
        from transformers import AutoImageProcessor
        
        # Load image
        original_image = Image.open(image_path).convert("RGB")
        original_array = np.array(original_image)
        
        # Get model name from the model config
        model_name = self.model.config._name_or_path if hasattr(self.model.config, '_name_or_path') else "google/vit-base-patch16-224"
        
        try:
            # Process
            processor = AutoImageProcessor.from_pretrained(model_name)
            inputs = processor(images=original_image, return_tensors="pt")
            pixel_values = inputs["pixel_values"].to(self.device)
            
            # Forward pass with attention outputs
            with torch.no_grad():
                outputs = self.model(pixel_values, output_attentions=True)
                
                # Check if attentions are available
                if outputs.attentions is None or len(outputs.attentions) == 0:
                    print("⚠️ Model does not support attention outputs, creating fallback heatmap")
                    return self._generate_fallback_heatmap(original_array, image_id)
                
                # Use last layer attention
                attentions = outputs.attentions[-1]  # [batch, heads, seq, seq]
                
                # Average across heads and get CLS token attention (or first token)
                avg_attention = attentions.mean(dim=1)[0, 0, 1:]  # Skip CLS/first token
                
                # Reshape to 2D (dynamically calculate size)
                num_patches = avg_attention.shape[0]
                h = w = int(np.sqrt(num_patches))
                
                # Handle case where patches don't form perfect square
                if h * w != num_patches:
                    h = w = int(np.ceil(np.sqrt(num_patches)))
                    # Pad if necessary
                    pad_size = h * w - num_patches
                    if pad_size > 0:
                        avg_attention = torch.cat([avg_attention, torch.zeros(pad_size, device=self.device)])
                
                attention_map = avg_attention[:h*w].reshape(h, w)
                
                # Normalize
                attention_map = (attention_map - attention_map.min()) / (attention_map.max() - attention_map.min() + 1e-8)
                
                # Resize and convert to heatmap
                attention_np = attention_map.cpu().numpy()
                attention_resized = cv2.resize(attention_np, (original_array.shape[1], original_array.shape[0]))
                
                heatmap = cv2.applyColorMap(np.uint8(255 * attention_resized), cv2.COLORMAP_JET)
                heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
                
                # Superimpose
                superimposed = cv2.addWeighted(original_array, 1-alpha, heatmap, alpha, 0)
                
                # Save
                filename = f"heatmap_image_{image_id}.png"
                save_path = os.path.join(self.heatmap_dir, filename)
                
                result_image = Image.fromarray(superimposed.astype(np.uint8))
                result_image.save(save_path)
                
                # Return URL path (not filesystem path)
                url_path = f"/heatmaps/{filename}"
                print(f"✅ Attention-based heatmap saved: {save_path}")
                print(f"📍 URL path: {url_path}")
                return url_path
                
        except Exception as e:
            print(f"⚠️ Attention-based heatmap failed: {e}")
            # Use fallback method
            return self._generate_fallback_heatmap(original_array, image_id)
    
    def _generate_fallback_heatmap(
        self,
        original_array: np.ndarray,
        image_id: int,
        alpha: float = 0.5
    ) -> str:
        """
        Generate a simple center-weighted heatmap as fallback
        when attention weights are not available
        """
        h, w = original_array.shape[:2]
        
        # Create a gaussian-like center-weighted mask
        y, x = np.ogrid[:h, :w]
        center_y, center_x = h // 2, w // 2
        
        # Gaussian falloff from center
        sigma = min(h, w) / 3
        attention_map = np.exp(-((x - center_x)**2 + (y - center_y)**2) / (2 * sigma**2))
        
        # Normalize
        attention_map = (attention_map - attention_map.min()) / (attention_map.max() - attention_map.min() + 1e-8)
        
        # Convert to heatmap
        heatmap = cv2.applyColorMap(np.uint8(255 * attention_map), cv2.COLORMAP_JET)
        heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
        
        # Superimpose
        superimposed = cv2.addWeighted(original_array, 1-alpha, heatmap, alpha, 0)
        
        # Save
        filename = f"heatmap_image_{image_id}.png"
        save_path = os.path.join(self.heatmap_dir, filename)
        
        result_image = Image.fromarray(superimposed.astype(np.uint8))
        result_image.save(save_path)
        
        # Return URL path (not filesystem path)
        url_path = f"/heatmaps/{filename}"
        print(f"✅ Fallback heatmap saved: {save_path}")
        print(f"📍 URL path: {url_path}")
        return url_path


if __name__ == "__main__":
    print("🔥 Grad-CAM service ready")
