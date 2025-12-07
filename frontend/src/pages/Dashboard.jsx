import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { LogOut, RefreshCw } from 'lucide-react';
import { analysisAPI } from '../api/api';
import Navbar from '../components/Navbar';
import TriageTable from '../components/TriageTable';

function Dashboard() {
  const navigate = useNavigate();
  const [triageData, setTriageData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [stats, setStats] = useState({
    total: 0,
    critical: 0,
    urgent: 0,
    normal: 0,
    validated: 0,
  });

  const fetchTriageData = async () => {
    setLoading(true);
    setError('');
    
    try {
      const data = await analysisAPI.getTriageList();
      setTriageData(data);
      
      // Calculate statistics
      const statsCalc = {
        total: data.length,
        critical: data.filter(item => item.priority === 'Critical').length,
        urgent: data.filter(item => item.priority === 'Urgent').length,
        normal: data.filter(item => item.priority === 'Normal').length,
        validated: data.filter(item => item.validated).length,
      };
      setStats(statsCalc);
    } catch (err) {
      setError('Failed to load triage data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTriageData();
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <Navbar onLogout={handleLogout} />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Triage Dashboard
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            AI-analyzed chest X-rays sorted by priority
          </p>
        </div>

        {/* Statistics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-8">
          <StatCard
            title="Total Cases"
            value={stats.total}
            color="blue"
          />
          <StatCard
            title="Critical"
            value={stats.critical}
            color="red"
          />
          <StatCard
            title="Urgent"
            value={stats.urgent}
            color="yellow"
          />
          <StatCard
            title="Normal"
            value={stats.normal}
            color="green"
          />
          <StatCard
            title="Validated"
            value={stats.validated}
            color="purple"
          />
        </div>

        {/* Actions */}
        <div className="flex justify-between items-center mb-6">
          <button
            onClick={fetchTriageData}
            className="btn-secondary flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          
          <button
            onClick={() => navigate('/upload')}
            className="btn-primary"
          >
            Upload New Image
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {/* Triage Table */}
        {loading ? (
          <div className="card text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-medical-blue mx-auto"></div>
            <p className="text-gray-600 dark:text-gray-400 mt-4">Loading triage data...</p>
          </div>
        ) : (
          <TriageTable data={triageData} onRefresh={fetchTriageData} />
        )}
      </div>
    </div>
  );
}

// Stat Card Component
function StatCard({ title, value, color }) {
  const colorClasses = {
    blue: 'bg-blue-50 text-blue-700 border-blue-200',
    red: 'bg-red-50 text-red-700 border-red-200',
    yellow: 'bg-yellow-50 text-yellow-700 border-yellow-200',
    green: 'bg-green-50 text-green-700 border-green-200',
    purple: 'bg-purple-50 text-purple-700 border-purple-200',
  };

  return (
    <div className={`card border-2 ${colorClasses[color]}`}>
      <p className="text-sm font-medium mb-1">{title}</p>
      <p className="text-3xl font-bold">{value}</p>
    </div>
  );
}

export default Dashboard;
