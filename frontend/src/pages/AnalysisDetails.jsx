import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle, XCircle, FileText, Download } from 'lucide-react';
import { analysisAPI } from '../api/api';
import Navbar from '../components/Navbar';
import HeatmapViewer from '../components/HeatmapViewer';
import PriorityBadge from '../components/PriorityBadge';

function AnalysisDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [validating, setValidating] = useState(false);
  const [validationNotes, setValidationNotes] = useState('');
  const [generatingReport, setGeneratingReport] = useState(false);
  const [reportUrl, setReportUrl] = useState(null);

  useEffect(() => {
    fetchAnalysisDetails();
  }, [id]);

  const fetchAnalysisDetails = async () => {
    setLoading(true);
    setError('');

    try {
      const data = await analysisAPI.getAnalysisDetails(id);
      setAnalysis(data);
    } catch (err) {
      setError('Failed to load analysis details');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleValidate = async (validated) => {
    setValidating(true);
    
    try {
      await analysisAPI.validateAnalysis(id, validated, validationNotes);
      await fetchAnalysisDetails(); // Refresh data
      setValidationNotes('');
    } catch (err) {
      console.error('Validation error:', err);
      alert('Validation failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setValidating(false);
    }
  };

  const handleGenerateReport = async () => {
    setGeneratingReport(true);
    setReportUrl(null);
    
    try {
      const response = await analysisAPI.generateReport(id);
      setReportUrl(response.report_url);
      
      // Auto-download PDF
      const downloadUrl = `http://localhost:8000${response.report_url}`;
      window.open(downloadUrl, '_blank');
      
      alert('Medical report generated successfully!');
    } catch (err) {
      console.error('Report generation error:', err);
      alert('Failed to generate report: ' + (err.response?.data?.detail || err.message));
    } finally {
      setGeneratingReport(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <Navbar onLogout={handleLogout} />
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="card text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-medical-blue mx-auto"></div>
            <p className="text-gray-600 dark:text-gray-400 mt-4">Loading analysis...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <Navbar onLogout={handleLogout} />
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
            {error || 'Analysis not found'}
          </div>
          <button
            onClick={() => navigate('/dashboard')}
            className="btn-secondary mt-4 flex items-center gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <Navbar onLogout={handleLogout} />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-6">
          <button
            onClick={() => navigate('/dashboard')}
            className="btn-secondary mb-4 flex items-center gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </button>
          
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Analysis Details
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Patient: {analysis.patient_name}
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left Column - Images */}
          <div className="space-y-6">
            {/* Original Image */}
            <div className="card">
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                Original X-Ray
              </h2>
              <img
                src={`http://localhost:8000${analysis.image_filepath}`}
                alt="Original X-Ray"
                className="w-full rounded-lg"
                onError={(e) => {
                  console.error('Image failed to load:', analysis.image_filepath);
                  e.target.style.display = 'none';
                }}
              />
            </div>

            {/* Heatmap */}
            {analysis.heatmap_path && (
              <HeatmapViewer heatmapPath={analysis.heatmap_path} />
            )}
          </div>

          {/* Right Column - Analysis Results */}
          <div className="space-y-6">
            {/* Results Card */}
            <div className="card">
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                AI Analysis Results
              </h2>

              <div className="space-y-4">
                {/* Prediction */}
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-gray-800 dark:to-gray-700 p-4 rounded-lg">
                  <label className="text-sm font-medium text-gray-600 dark:text-gray-400">
                    Medical Diagnosis
                  </label>
                  <div className="flex items-center gap-3 mt-2">
                    <p className={`text-3xl font-bold ${
                      analysis.prediction === 'Normal' ? 'text-green-600' : 'text-orange-600'
                    }`}>
                      {analysis.prediction}
                    </p>
                  </div>
                </div>

                {/* Confidence */}
                <div>
                  <label className="text-sm font-medium text-gray-600 dark:text-gray-400">
                    Confidence
                  </label>
                  <div className="flex items-center gap-3 mt-1">
                    <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-3">
                      <div
                        className="bg-medical-blue h-3 rounded-full transition-all"
                        style={{ width: `${analysis.confidence * 100}%` }}
                      />
                    </div>
                    <span className="text-lg font-semibold text-gray-900 dark:text-white">
                      {(analysis.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                </div>

                {/* Priority */}
                <div>
                  <label className="text-sm font-medium text-gray-600 dark:text-gray-400 block mb-2">
                    Priority Level
                  </label>
                  <PriorityBadge priority={analysis.priority} size="large" />
                </div>

                {/* Validation Status */}
                <div>
                  <label className="text-sm font-medium text-gray-600 dark:text-gray-400 block mb-2">
                    Validation Status
                  </label>
                  {analysis.validation_status === 'Validated' ? (
                    <span className="inline-flex items-center gap-2 bg-green-100 text-green-800 px-4 py-2 rounded-lg font-semibold">
                      <CheckCircle className="w-5 h-5" />
                      Validated
                    </span>
                  ) : analysis.validation_status === 'Rejected' ? (
                    <span className="inline-flex items-center gap-2 bg-red-100 text-red-800 px-4 py-2 rounded-lg font-semibold">
                      <XCircle className="w-5 h-5" />
                      Rejected
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-2 bg-gray-100 text-gray-800 px-4 py-2 rounded-lg font-semibold">
                      Pending Validation
                    </span>
                  )}
                </div>

                {/* Analysis Date */}
                <div>
                  <label className="text-sm font-medium text-gray-600 dark:text-gray-400">
                    Analysis Date
                  </label>
                  <p className="text-gray-900 dark:text-white">
                    {new Date(analysis.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
            </div>

            {/* Validation Card */}
            {analysis.validation_status === 'Pending' && (
              <div className="card">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                  Radiologist Validation
                </h2>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      Validation Notes (Optional)
                    </label>
                    <textarea
                      value={validationNotes}
                      onChange={(e) => setValidationNotes(e.target.value)}
                      rows="3"
                      className="input-field"
                      placeholder="Add any additional notes..."
                    />
                  </div>

                  <div className="flex gap-3">
                    <button
                      onClick={() => handleValidate(true)}
                      disabled={validating}
                      className="flex-1 bg-green-600 hover:bg-green-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
                    >
                      <CheckCircle className="w-5 h-5" />
                      Validate
                    </button>
                    
                    <button
                      onClick={() => handleValidate(false)}
                      disabled={validating}
                      className="flex-1 bg-red-600 hover:bg-red-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
                    >
                      <XCircle className="w-5 h-5" />
                      Reject
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Generate Report Card */}
            <div className="card">
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                Medical Report Generation
              </h2>
              
              <p className="text-gray-600 dark:text-gray-400 mb-4">
                Generate a comprehensive AI-powered medical report including X-ray analysis, 
                clinical findings, and recommendations in PDF format.
              </p>

              <button
                onClick={handleGenerateReport}
                disabled={generatingReport}
                className="w-full bg-medical-blue hover:bg-blue-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
              >
                {generatingReport ? (
                  <>
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                    Generating Report... (This may take 30-60s on first run)
                  </>
                ) : (
                  <>
                    <FileText className="w-5 h-5" />
                    Generate Medical Report
                  </>
                )}
              </button>

              {reportUrl && (
                <div className="mt-4 bg-green-50 border border-green-200 rounded-lg p-4">
                  <p className="text-green-800 font-medium mb-2 flex items-center gap-2">
                    <CheckCircle className="w-5 h-5" />
                    Report generated successfully!
                  </p>
                  <a
                    href={`http://localhost:8000${reportUrl}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 text-medical-blue hover:underline"
                  >
                    <Download className="w-4 h-4" />
                    Download PDF Report
                  </a>
                </div>
              )}

              {generatingReport && (
                <div className="mt-4 bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <p className="text-blue-800 text-sm">
                    <strong>Note:</strong> The AI model is downloading and analyzing the X-ray. 
                    This takes about 30-60 seconds on the first run. Please wait...
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AnalysisDetails;
