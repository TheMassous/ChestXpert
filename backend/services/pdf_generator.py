"""
PDF Medical Report Generator
Creates professional PDF reports with images and AI-generated text
"""
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import os
from PIL import Image


class MedicalPDFGenerator:
    """Generate professional PDF medical reports"""
    
    def __init__(self):
        self.reports_dir = os.getenv("REPORTS_DIR", "../data/reports")
        os.makedirs(self.reports_dir, exist_ok=True)
        
    def create_report(
        self,
        patient_data: dict,
        analysis_data: dict,
        ai_report: dict,
        xray_path: str,
        heatmap_path: str
    ) -> str:
        """
        Generate PDF medical report
        
        Returns:
            Path to generated PDF file
        """
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        pdf_filename = f"medical_report_{analysis_data.get('id', 'unknown')}_{timestamp}.pdf"
        pdf_path = os.path.join(self.reports_dir, pdf_filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                              topMargin=0.5*inch, bottomMargin=0.5*inch)
        story = []
        
        # Get styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            textColor=colors.HexColor('#1E3A8A'),
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#2563EB'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        )
        
        # === HEADER ===
        story.append(Paragraph("MEDICAL IMAGING REPORT", title_style))
        story.append(Paragraph("CHEST X-RAY ANALYSIS", styles['Heading3']))
        story.append(Spacer(1, 0.3*inch))
        
        # === PATIENT INFORMATION ===
        age = patient_data.get('age')
        patient_table_data = [
            ['Patient Name:', patient_data.get('name', 'N/A'), 'Age:', f"{age} years" if age is not None else 'Not specified'],
            ['MRN:', patient_data.get('mrn', 'N/A'), 'Gender:', patient_data.get('gender', 'N/A')],
            ['Exam Date:', analysis_data.get('created_at', datetime.now()).strftime('%B %d, %Y'), 
             'Time:', analysis_data.get('created_at', datetime.now()).strftime('%H:%M UTC')]
        ]
        
        patient_table = Table(patient_table_data, colWidths=[1.3*inch, 2.2*inch, 1*inch, 2*inch])
        patient_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F3F4F6')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#374151')),
            ('TEXTCOLOR', (2, 0), (2, -1), colors.HexColor('#374151')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#D1D5DB')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        
        story.append(patient_table)
        story.append(Spacer(1, 0.3*inch))
        
        # === IMAGES ===
        try:
            # Convert URL paths to filesystem paths
            upload_dir = os.getenv("UPLOAD_DIR", "../data/uploads")
            heatmap_dir = os.getenv("HEATMAP_DIR", "../data/heatmaps")
            
            if xray_path.startswith("/uploads/"):
                xray_fs_path = os.path.join(upload_dir, xray_path.replace("/uploads/", ""))
            else:
                xray_fs_path = xray_path
            
            if heatmap_path and heatmap_path.startswith("/heatmaps/"):
                heatmap_fs_path = os.path.join(heatmap_dir, heatmap_path.replace("/heatmaps/", ""))
            else:
                heatmap_fs_path = heatmap_path
            
            images_to_show = []
            labels = []
            
            if os.path.exists(xray_fs_path):
                img = RLImage(xray_fs_path, width=2.8*inch, height=2.8*inch)
                images_to_show.append(img)
                labels.append(Paragraph("<b>Original Chest X-Ray</b>", styles['Normal']))
            
            if heatmap_path and os.path.exists(heatmap_fs_path):
                img = RLImage(heatmap_fs_path, width=2.8*inch, height=2.8*inch)
                images_to_show.append(img)
                labels.append(Paragraph("<b>AI Attention Heatmap</b>", styles['Normal']))
            
            if images_to_show:
                img_table = Table([images_to_show, labels], colWidths=[3*inch] * len(images_to_show))
                img_table.setStyle(TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ]))
                story.append(img_table)
                story.append(Spacer(1, 0.3*inch))
        except Exception as e:
            print(f"⚠️ Could not add images to PDF: {e}")
        
        # === CLINICAL IMPRESSION ===
        story.append(Paragraph("CLINICAL IMPRESSION", section_style))
        story.append(Paragraph(ai_report.get('clinical_impression', 'Not available'), styles['BodyText']))
        story.append(Spacer(1, 0.2*inch))
        
        # === DETAILED FINDINGS ===
        story.append(Paragraph("DETAILED FINDINGS", section_style))
        findings_text = ai_report.get('detailed_findings', 'Not available').replace('\n', '<br/>')
        story.append(Paragraph(findings_text, styles['BodyText']))
        story.append(Spacer(1, 0.2*inch))
        
        # === RECOMMENDATIONS ===
        story.append(Paragraph("RECOMMENDATIONS", section_style))
        recommendations_text = ai_report.get('recommendations', 'Not available').replace('\n', '<br/>')
        story.append(Paragraph(recommendations_text, styles['BodyText']))
        story.append(Spacer(1, 0.2*inch))
        
        # === AI METRICS TABLE ===
        story.append(Paragraph("AI ANALYSIS METRICS", section_style))
        metrics_data = [
            ['Primary Finding:', analysis_data.get('prediction', 'N/A')],
            ['AI Confidence:', f"{analysis_data.get('confidence', 0) * 100:.1f}%"],
            ['Priority Level:', analysis_data.get('priority', 'N/A')],
            ['Validation Status:', analysis_data.get('validation_status', 'Pending')]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[2*inch, 4.5*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#EFF6FF')),
            ('BACKGROUND', (1, 0), (1, -1), colors.white),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1E40AF')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#BFDBFE')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(metrics_table)
        story.append(Spacer(1, 0.3*inch))
        
        # === DISCLAIMER ===
        disclaimer_style = ParagraphStyle(
            'Disclaimer',
            parent=styles['BodyText'],
            fontSize=9,
            textColor=colors.HexColor('#6B7280'),
            leftIndent=20,
            rightIndent=20
        )
        
        disclaimer_text = f"""
        <b>DISCLAIMER:</b> This report incorporates AI-assisted image analysis.
        The AI model provides diagnostic suggestions based on trained patterns from chest X-ray datasets. 
        Final clinical decisions should be made by qualified physicians after integrating this 
        information with patient history, physical examination, and other diagnostic data.
        """
        story.append(Paragraph(disclaimer_text, disclaimer_style))
        story.append(Spacer(1, 0.2*inch))
        
        # === FOOTER ===
        footer_data = [
            ['Report Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')],
            ['AI Model:', ai_report.get('model', 'Vision Transformer')],
            ['Processing Device:', ai_report.get('device', 'CPU')]
        ]
        
        footer_table = Table(footer_data, colWidths=[2*inch, 4.5*inch])
        footer_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#9CA3AF')),
            ('LINEABOVE', (0, 0), (-1, 0), 1, colors.HexColor('#D1D5DB')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        
        story.append(footer_table)
        
        # Build PDF
        doc.build(story)
        
        print(f"✅ PDF report generated: {pdf_path}")
        return pdf_path
