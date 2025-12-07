import React, { useState } from 'react';

function HeatmapViewer({ heatmapPath }) {
  const [imageError, setImageError] = useState(false);

  if (!heatmapPath) {
    return null;
  }

  if (imageError) {
    return (
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
          Grad-CAM Heatmap
        </h2>
        <div className="bg-yellow-50 border border-yellow-200 text-yellow-800 p-4 rounded-lg">
          <p className="text-sm">⚠️ Heatmap not available or failed to load</p>
          <p className="text-xs mt-1 text-yellow-600">Path: {heatmapPath}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
        Grad-CAM Heatmap
      </h2>
      <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
        AI-generated attention map showing areas of interest
      </p>
      <img
        src={`http://localhost:8000${heatmapPath}`}
        alt="Grad-CAM Heatmap"
        className="w-full rounded-lg border border-gray-200 dark:border-gray-700"
        onError={(e) => {
          console.error('Heatmap failed to load:', heatmapPath);
          setImageError(true);
        }}
      />
      <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
        <p className="text-xs text-blue-800 dark:text-blue-300">
          <strong>Explainability:</strong> Brighter areas indicate regions that influenced the AI's prediction the most.
        </p>
      </div>
    </div>
  );
}

export default HeatmapViewer;
