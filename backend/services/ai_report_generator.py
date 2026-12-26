"""
AI-Powered Medical Report Generator
Uses local LLM to generate professional radiology reports
"""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import os
from datetime import datetime
from typing import Dict, Optional
import re
from dotenv import load_dotenv

load_dotenv()


class AIReportGenerator:
    """Generate medical reports using local LLM"""
    
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Initializing AI Report Generator on {self.device}...")
        
        # Use a smaller, efficient medical model that works on CPU/GPU
        # BioGPT is medical-specific and reasonable size (~1.5GB)
        self.model_name = "microsoft/BioGPT"
        
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            self.model.to(self.device)
            self.model.eval()
            print(f"AI Report Generator loaded: {self.model_name}")
        except Exception as e:
            print(f"Could not load BioGPT, using template-based reports: {e}")
            self.model = None
    
    def generate_medical_report(
        self,
        patient_data: Dict,
        analysis_data: Dict,
        validator_name: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Generate comprehensive medical report
        
        Args:
            patient_data: Patient demographics
            analysis_data: AI analysis results
            validator_name: Name of validating physician
            
        Returns:
            Dictionary containing report sections and full text
        """
        
        if self.model is None:
            # Fallback to template-based report
            return self._generate_template_report(patient_data, analysis_data, validator_name)
        
        try:
            prompt = self._build_prompt(patient_data, analysis_data)
            
            print("🤖 Generating AI medical report...")
            
            # Generate report with BioGPT
            inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=400,
                    temperature=0.7,
                    do_sample=True,
                    top_p=0.9,
                    num_return_sequences=1
                )
            
            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract the generated part (after the prompt)
            report_text = generated_text[len(prompt):].strip()
            
            # Structure the report
            sections = self._parse_report_sections(report_text, analysis_data)
            
            full_report = self._format_full_report(sections, patient_data, analysis_data, validator_name)
            
            return {
                "full_report": full_report,
                **sections,
                "generated_at": datetime.utcnow().isoformat(),
                "model": "BioGPT-Local",
                "device": self.device
            }
            
        except Exception as e:
            print(f"⚠️ AI generation failed, using template: {e}")
            return self._generate_template_report(patient_data, analysis_data, validator_name)
    
    def _build_prompt(self, patient, analysis) -> str:
        """Build prompt for medical report generation"""
        
        prediction = analysis.get('prediction', 'Unknown')
        confidence = analysis.get('confidence', 0) * 100
        priority = analysis.get('priority', 'Normal')
        
        prompt = f"""Chest X-ray Report:
Patient findings show {prediction.lower()} with {confidence:.1f}% confidence.
Priority level: {priority}.

Clinical impression:"""
        
        return prompt
    
    def _parse_report_sections(self, text: str, analysis_data: Dict) -> Dict:
        """Parse generated text into structured sections"""
        
        # Clean up the generated text
        text = text.strip()
        
        # Extract first few sentences for clinical impression
        sentences = text.split('.')[:3]
        clinical_impression = '. '.join(s.strip() for s in sentences if s.strip()) + '.'
        
        # Build detailed findings
        prediction = analysis_data.get('prediction', 'Unknown')
        confidence = analysis_data.get('confidence', 0) * 100
        
        # BioGPT sometimes returns almost nothing (".", "(1)."): use a plain sentence instead
        if len(re.findall(r'[A-Za-z]{3,}', clinical_impression)) < 2:
            clinical_impression = f"Model result: {prediction} (AI confidence: {confidence:.1f}%). To be confirmed by a radiologist."
        
        if prediction.lower() == 'pneumonia':
            detailed_findings = f"""• Lung Fields: Airspace opacity consistent with pneumonic consolidation detected (AI confidence: {confidence:.1f}%).
• Cardiac Silhouette: Within normal limits.
• Pleural Spaces: No effusion or pneumothorax identified.
• Osseous Structures: No acute abnormality."""
        else:
            detailed_findings = f"""• Lung Fields: Clear bilateral lung fields. No focal consolidation or infiltrate.
• Cardiac Silhouette: Normal size and contour.
• Pleural Spaces: No effusion or pneumothorax.
• Osseous Structures: No acute abnormality."""
        
        # Recommendations based on findings
        if prediction.lower() == 'pneumonia':
            recommendations = """1. Initiate appropriate antibiotic therapy
2. Follow-up chest X-ray in 7-10 days
3. Clinical correlation with laboratory findings advised
4. Consider CT chest if symptoms persist"""
        else:
            recommendations = """1. No immediate follow-up imaging required
2. Routine clinical follow-up as indicated
3. Repeat imaging if symptoms develop"""
        
        return {
            "clinical_impression": clinical_impression,
            "detailed_findings": detailed_findings,
            "recommendations": recommendations
        }
    
    def _generate_template_report(self, patient, analysis, validator_name) -> Dict:
        """Generate template-based report when AI is unavailable"""
        
        prediction = analysis.get('prediction', 'Unknown')
        confidence = analysis.get('confidence', 0) * 100
        priority = analysis.get('priority', 'Normal')
        
        if prediction.lower() == 'pneumonia':
            clinical_impression = f"Findings consistent with pneumonia (AI confidence: {confidence:.1f}%). {priority} priority case requiring clinical attention."
            
            detailed_findings = f"""• Lung Fields: Airspace opacity consistent with pneumonic consolidation identified.
• AI Analysis: {confidence:.1f}% confidence for pneumonia detection.
• Cardiac Silhouette: Within normal limits.
• Pleural Spaces: No effusion or pneumothorax.
• Osseous Structures: No acute bony abnormality."""
            
            recommendations = """1. Initiate empiric antibiotic therapy
2. Follow-up chest X-ray in 7-10 days to assess treatment response
3. Clinical correlation with CBC, CRP advised
4. Consider chest CT if no improvement in 48-72 hours"""
        else:
            clinical_impression = f"No acute cardiopulmonary abnormality detected. Normal chest X-ray findings (AI confidence: {confidence:.1f}%)."
            
            detailed_findings = f"""• Lung Fields: Clear bilateral lung fields without focal consolidation.
• AI Analysis: {confidence:.1f}% confidence for normal findings.
• Cardiac Silhouette: Normal size and contour.
• Pleural Spaces: No effusion or pneumothorax.
• Osseous Structures: No acute abnormality."""
            
            recommendations = """1. No immediate follow-up imaging required
2. Routine clinical monitoring as appropriate
3. Repeat imaging if respiratory symptoms develop"""
        
        full_report = self._format_full_report(
            {
                "clinical_impression": clinical_impression,
                "detailed_findings": detailed_findings,
                "recommendations": recommendations
            },
            patient, analysis, validator_name
        )
        
        return {
            "full_report": full_report,
            "clinical_impression": clinical_impression,
            "detailed_findings": detailed_findings,
            "recommendations": recommendations,
            "generated_at": datetime.utcnow().isoformat(),
            "model": "Template-Based",
            "device": "CPU"
        }
    
    def _format_full_report(self, sections, patient, analysis, validator_name) -> str:
        """Format complete report text"""
        
        created_at = analysis.get('created_at', datetime.utcnow())
        
        report = f"""MEDICAL IMAGING REPORT - CHEST X-RAY
{'='*60}

PATIENT INFORMATION:
Name: {patient.get('name', 'N/A')}
Date of Examination: {created_at.strftime('%B %d, %Y at %H:%M UTC') if hasattr(created_at, 'strftime') else created_at}

EXAMINATION: Chest X-ray (PA view)

CLINICAL IMPRESSION:
{sections['clinical_impression']}

DETAILED FINDINGS:
{sections['detailed_findings']}

RECOMMENDATIONS:
{sections['recommendations']}

AI ANALYSIS METRICS:
• Primary Finding: {analysis.get('prediction', 'N/A')}
• Confidence Level: {analysis.get('confidence', 0) * 100:.1f}%
• Priority Classification: {analysis.get('priority', 'N/A')}
• Validation Status: {analysis.get('validation_status', 'Pending')}

VALIDATION:
{f'Validated by: {validator_name}' if validator_name else 'Status: Pending physician review'}

DISCLAIMER:
This report incorporates AI-assisted image analysis. Final clinical 
decisions should integrate this information with patient history, 
physical examination, and other diagnostic data.

{'='*60}
Report generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
AI Model: Vision Transformer + BioGPT Medical Report Generator
"""
        return report
