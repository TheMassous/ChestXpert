import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, CheckCircle, Trash2, XCircle } from 'lucide-react';
import PriorityBadge from './PriorityBadge';
import { getPriorityColor } from '../utils/diseaseHelpers';
import { analysisAPI } from '../api/api';

function TriageTable({ data, onRefresh }) {
  const navigate = useNavigate();
  const [selectedItems, setSelectedItems] = useState([]);
  const [deleting, setDeleting] = useState(false);

  const handleSelectAll = (e) => {
    if (e.target.checked) {
      setSelectedItems(data.map(item => item.analysis_id));
    } else {
      setSelectedItems([]);
    }
  };

  const handleSelectItem = (analysisId) => {
    setSelectedItems(prev => {
      if (prev.includes(analysisId)) {
        return prev.filter(id => id !== analysisId);
      } else {
        return [...prev, analysisId];
      }
    });
  };

  const handleDeleteSelected = async () => {
    if (selectedItems.length === 0) return;
    
    if (!confirm(`Are you sure you want to delete ${selectedItems.length} analysis result(s)?`)) {
      return;
    }

    setDeleting(true);
    try {
      await Promise.all(selectedItems.map(id => analysisAPI.deleteAnalysis(id)));
      setSelectedItems([]);
      if (onRefresh) onRefresh();
    } catch (err) {
      alert('Failed to delete some analyses: ' + err.message);
    } finally {
      setDeleting(false);
    }
  };

  if (!data || data.length === 0) {
    return (
      <div className="card text-center py-12">
        <p className="text-gray-500 dark:text-gray-400 text-lg">
          No analysis results yet. Upload an image to get started.
        </p>
        <button
          onClick={() => navigate('/upload')}
          className="btn-primary mt-4"
        >
          Upload Image
        </button>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden p-0">
      {/* Bulk Actions Bar */}
      {selectedItems.length > 0 && (
        <div className="bg-blue-50 dark:bg-blue-900 border-b border-blue-200 dark:border-blue-700 px-6 py-3">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-blue-900 dark:text-blue-100">
              {selectedItems.length} item(s) selected
            </span>
            <button
              onClick={handleDeleteSelected}
              disabled={deleting}
              className="flex items-center gap-2 bg-red-600 hover:bg-red-700 disabled:bg-red-400 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
            >
              <Trash2 className="w-4 h-4" />
              {deleting ? 'Deleting...' : 'Delete Selected'}
            </button>
          </div>
        </div>
      )}
      
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-gray-50 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
            <tr>
              <th className="px-6 py-3 text-left">
                <input
                  type="checkbox"
                  checked={selectedItems.length === data.length && data.length > 0}
                  onChange={handleSelectAll}
                  className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                />
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Patient
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Prediction
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Confidence
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Priority
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Date
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
            {data.map((item) => (
              <tr
                key={item.analysis_id}
                className={`hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors ${
                  selectedItems.includes(item.analysis_id) ? 'bg-blue-50 dark:bg-blue-900' : ''
                }`}
              >
                <td className="px-6 py-4 whitespace-nowrap">
                  <input
                    type="checkbox"
                    checked={selectedItems.includes(item.analysis_id)}
                    onChange={() => handleSelectItem(item.analysis_id)}
                    onClick={(e) => e.stopPropagation()}
                    className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                  />
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  <div className="text-sm font-medium text-gray-900 dark:text-white">
                    {item.patient_name}
                  </div>
                  <div className="text-xs text-gray-500 dark:text-gray-400">
                    ID: {item.patient_id}
                  </div>
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  <div className="flex items-center gap-2">
                    <span className={`text-sm font-semibold ${getPriorityColor(item.priority)}`}>
                      {item.prediction}
                    </span>
                  </div>
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  <div className="flex items-center gap-2">
                    <div className="w-16 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                      <div
                        className="bg-medical-blue h-2 rounded-full"
                        style={{ width: `${item.confidence * 100}%` }}
                      />
                    </div>
                    <span className="text-sm font-semibold text-gray-700 dark:text-gray-300">
                      {(item.confidence * 100).toFixed(0)}%
                    </span>
                  </div>
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  <PriorityBadge priority={item.priority} size="small" />
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  {item.validation_status === 'Validated' ? (
                    <span className="inline-flex items-center gap-1 text-green-700 dark:text-green-400 text-sm font-medium">
                      <CheckCircle className="w-4 h-4" />
                      Validated
                    </span>
                  ) : item.validation_status === 'Rejected' ? (
                    <span className="inline-flex items-center gap-1 text-red-700 dark:text-red-400 text-sm font-medium">
                      <XCircle className="w-4 h-4" />
                      Rejected
                    </span>
                  ) : (
                    <span className="text-gray-500 dark:text-gray-400 text-sm">
                      Pending
                    </span>
                  )}
                </td>
                <td
                  className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400 cursor-pointer"
                  onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                >
                  {new Date(item.created_at).toLocaleDateString()}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/analysis/${item.analysis_id}`);
                    }}
                    className="text-medical-blue hover:text-medical-blue-dark font-medium flex items-center gap-1"
                  >
                    <Eye className="w-4 h-4" />
                    View
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default TriageTable;
