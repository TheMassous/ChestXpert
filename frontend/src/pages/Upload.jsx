import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload as UploadIcon, CheckCircle } from 'lucide-react';
import { patientAPI, analysisAPI } from '../api/api';
import Navbar from '../components/Navbar';
import UploadForm from '../components/UploadForm';
import { getPriorityBadgeColor } from '../utils/diseaseHelpers';

function Upload() {
  const navigate = useNavigate();
  const [patients, setPatients] = useState([]);
  const [selectedPatient, setSelectedPatient] = useState('');
  const [newPatientMode, setNewPatientMode] = useState(false);
  const [newPatientName, setNewPatientName] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchPatients();
  }, []);

  const fetchPatients = async () => {
    try {
      const data = await patientAPI.getAll();
      setPatients(data);
    } catch (err) {
      console.error('Failed to fetch patients', err);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setSelectedFile(file);
      setUploadSuccess(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    setUploadSuccess(false);

    try {
      let patientId = selectedPatient;

      // Create new patient if needed
      if (newPatientMode && newPatientName) {
        const newPatient = await patientAPI.create({
          name: newPatientName,
          birth_date: null,
          notes: 'Created during image upload',
        });
        patientId = newPatient.id;
      }

      if (!patientId) {
        throw new Error('Please select or create a patient');
      }

      // Upload image
      const uploadResp = await analysisAPI.uploadImage(selectedFile, patientId);
      
      // Run analysis
      const analysisResp = await analysisAPI.runAnalysis(uploadResp.image_id);
      
      setUploadResult({
        ...uploadResp,
        ...analysisResp,
      });
      setUploadSuccess(true);
      
      // Reset form
      setSelectedFile(null);
      setSelectedPatient('');
      setNewPatientName('');
      setNewPatientMode(false);

    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <Navbar onLogout={handleLogout} />

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Upload Medical Image
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Upload chest X-ray for AI analysis
          </p>
        </div>

        {/* Success Message */}
        {uploadSuccess && uploadResult && (
          <div className="bg-green-50 border border-green-200 rounded-lg p-6 mb-6 animate-slide-in">
            <div className="flex items-start gap-3">
              <CheckCircle className="w-6 h-6 text-green-600 flex-shrink-0 mt-1" />
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-green-900 mb-4">
                  ✅ Analysis Complete!
                </h3>
                <div className="space-y-3">
                  {/* Patient Info */}
                  <div className="bg-white rounded p-3 shadow-sm">
                    <span className="text-xs font-semibold text-gray-500 uppercase">Patient</span>
                    <p className="text-base font-medium text-gray-900">{uploadResult.patient_name}</p>
                  </div>
                  
                  {/* All Detected Diseases */}
                  <div className="bg-white rounded p-4 shadow-sm">
                    <span className="text-xs font-semibold text-gray-500 uppercase mb-3 block">
                      Detected Pathologies
                    </span>
                    
                    {/* Primary Diagnosis */}
                    <div className="mb-3 pb-3 border-b border-gray-200">
                      <div className="flex items-center gap-2 mb-1">
                        <div>
                          <p className="text-xl font-bold text-gray-900">{uploadResult.prediction}</p>
                          <p className="text-sm text-gray-500">Primary finding</p>
                        </div>
                        <span className="ml-auto text-lg font-bold text-blue-600">
                          {(uploadResult.confidence * 100).toFixed(1)}%
                        </span>
                      </div>
                    </div>
                    
                    {/* All Probabilities */}
                    {uploadResult.all_probabilities && Object.keys(uploadResult.all_probabilities).length > 0 && (
                      <div className="space-y-2">
                        <p className="text-xs font-medium text-gray-600 mb-2">All probabilities:</p>
                        {Object.entries(uploadResult.all_probabilities)
                          .sort(([, a], [, b]) => b - a)
                          .map(([disease, prob]) => (
                            <div key={disease} className="flex items-center gap-2 py-1">
                              <span className="flex-1 font-medium text-gray-700">{disease}</span>
                              <div className="flex items-center gap-2">
                                <div className="w-24 bg-gray-200 rounded-full h-2">
                                  <div 
                                    className="bg-blue-500 h-2 rounded-full"
                                    style={{ width: `${prob * 100}%` }}
                                  />
                                </div>
                                <span className="text-sm font-semibold text-gray-600 min-w-[45px] text-right">
                                  {(prob * 100).toFixed(1)}%
                                </span>
                              </div>
                            </div>
                          ))
                        }
                      </div>
                    )}
                  </div>
                  
                  {/* Priority Badge */}
                  <div className="bg-white rounded p-3 shadow-sm">
                    <span className="text-xs font-semibold text-gray-500 uppercase">Triage Priority</span>
                    <p className="text-base mt-2">
                      <span className={`inline-flex items-center gap-2 px-4 py-2 rounded-full font-semibold text-base ${getPriorityBadgeColor(uploadResult.priority)}`}>
                        {uploadResult.priority === 'Critical' && '🚨'}
                        {uploadResult.priority === 'Urgent' && '⚠️'}
                        {uploadResult.priority === 'Normal' && '✅'}
                        {uploadResult.priority}
                      </span>
                    </p>
                  </div>
                </div>
                
                <button
                  onClick={() => navigate('/dashboard')}
                  className="btn-primary mt-4 w-full"
                >
                  📊 View in Dashboard
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {/* Upload Form */}
        <div className="card">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Patient Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Patient
              </label>
              
              {!newPatientMode ? (
                <div className="space-y-2">
                  <select
                    value={selectedPatient}
                    onChange={(e) => setSelectedPatient(e.target.value)}
                    className="input-field"
                    required={!newPatientMode}
                  >
                    <option value="">Select existing patient</option>
                    {patients.map((patient) => (
                      <option key={patient.id} value={patient.id}>
                        {patient.name}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => setNewPatientMode(true)}
                    className="text-sm text-medical-blue hover:underline"
                  >
                    + Create new patient
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <input
                    type="text"
                    value={newPatientName}
                    onChange={(e) => setNewPatientName(e.target.value)}
                    placeholder="Enter patient name"
                    className="input-field"
                    required={newPatientMode}
                  />
                  <button
                    type="button"
                    onClick={() => setNewPatientMode(false)}
                    className="text-sm text-gray-600 hover:underline"
                  >
                    ← Back to existing patients
                  </button>
                </div>
              )}
            </div>

            {/* File Upload */}
            <UploadForm
              selectedFile={selectedFile}
              onFileChange={handleFileChange}
            />

            {/* Submit Button */}
            <button
              type="submit"
              disabled={!selectedFile || loading}
              className="w-full btn-primary py-3 text-lg font-semibold disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                  Analyzing...
                </>
              ) : (
                <>
                  <UploadIcon className="w-5 h-5" />
                  Upload & Analyze
                </>
              )}
            </button>
          </form>
        </div>

        {/* Info Box */}
        <div className="mt-8 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
          <p className="text-sm text-blue-800 dark:text-blue-300">
            <strong>Privacy Notice:</strong> All images are processed locally on this device. 
            Your data never leaves this machine and is stored securely on local storage.
          </p>
        </div>
      </div>
    </div>
  );
}

export default Upload;
