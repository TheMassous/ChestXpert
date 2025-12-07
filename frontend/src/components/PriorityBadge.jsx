import React from 'react';

function PriorityBadge({ priority, size = 'medium' }) {
  const sizeClasses = {
    small: 'px-2 py-0.5 text-xs',
    medium: 'px-3 py-1 text-sm',
    large: 'px-4 py-2 text-base',
  };

  const priorityClasses = {
    Critical: 'badge-critical',
    Urgent: 'badge-urgent',
    Normal: 'badge-normal',
  };

  const priorityIcons = {
    Critical: '🔴',
    Urgent: '🟡',
    Normal: '🟢',
  };

  return (
    <span className={`${priorityClasses[priority] || 'badge-normal'} ${sizeClasses[size]} inline-flex items-center gap-1.5 font-semibold`}>
      <span>{priorityIcons[priority]}</span>
      {priority}
    </span>
  );
}

export default PriorityBadge;
