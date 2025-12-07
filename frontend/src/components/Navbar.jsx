import React from 'react';
import { Activity, LogOut } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

function Navbar({ onLogout }) {
  const navigate = useNavigate();

  return (
    <nav className="bg-white dark:bg-gray-800 shadow-md border-b border-gray-200 dark:border-gray-700">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <div 
            className="flex items-center gap-3 cursor-pointer"
            onClick={() => navigate('/dashboard')}
          >
            <div className="bg-medical-blue rounded-lg p-2">
              <Activity className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-gray-900 dark:text-white">
                ChestXpert
              </h1>
              <p className="text-xs text-gray-500 dark:text-gray-400">
                AI-Powered Analysis
              </p>
            </div>
          </div>

          {/* Navigation Links */}
          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate('/dashboard')}
              className="text-gray-700 dark:text-gray-300 hover:text-medical-blue dark:hover:text-medical-blue-light font-medium transition-colors"
            >
              Dashboard
            </button>
            <button
              onClick={() => navigate('/upload')}
              className="text-gray-700 dark:text-gray-300 hover:text-medical-blue dark:hover:text-medical-blue-light font-medium transition-colors"
            >
              Upload
            </button>
            <button
              onClick={onLogout}
              className="flex items-center gap-2 text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 font-medium transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
        </div>
      </div>
    </nav>
  );
}

export default Navbar;
