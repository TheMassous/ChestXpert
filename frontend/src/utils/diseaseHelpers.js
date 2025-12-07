/**
 * Priority Display Helpers
 * Provides styling utilities for priority and validation status
 */

/**
 * Get color class for priority text
 */
export function getPriorityColor(priority) {
  const colors = {
    "Critical": "text-red-600",
    "Urgent": "text-orange-600",
    "Normal": "text-green-600",
    "Validated": "text-purple-600"
  };
  return colors[priority] || "text-gray-600";
}

/**
 * Get background color class for priority badge
 */
export function getPriorityBadgeColor(priority) {
  const colors = {
    "Critical": "bg-red-100 text-red-800 border border-red-300",
    "Urgent": "bg-orange-100 text-orange-800 border border-orange-300",
    "Normal": "bg-green-100 text-green-800 border border-green-300",
    "Validated": "bg-purple-100 text-purple-800 border border-purple-300"
  };
  return colors[priority] || "bg-gray-100 text-gray-800 border border-gray-300";
}

/**
 * Get severity level for sorting
 */
export function getPrioritySeverity(priority) {
  const severity = {
    "Critical": 1,
    "Urgent": 2,
    "Normal": 3,
    "Validated": 4
  };
  return severity[priority] || 5;
}
