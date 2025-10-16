import React from 'react';

/**
 * Custom Feature Icons Component
 * 
 * This component provides custom SVG icons for the feature cards that match
 * the DevSimDienst logo design language with gradients, modern styling, and
 * consistent visual elements.
 */

interface FeatureIconProps {
  className?: string;
  size?: number;
}

// AI Project Scaffolding Icon
export const AIScaffoldingIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#aiGradient)" />
    
    {/* Brain-like structure */}
    <path
      d="M16 20C16 18 18 16 20 16C22 16 24 18 24 20C24 22 22 24 20 24C18 24 16 22 16 20Z"
      fill="white"
      opacity="0.9"
    />
    <path
      d="M28 20C28 18 30 16 32 16C34 16 36 18 36 20C36 22 34 24 32 24C30 24 28 22 28 20Z"
      fill="white"
      opacity="0.9"
    />
    
    {/* Central processing nodes */}
    <circle cx="24" cy="28" r="3" fill="white" opacity="0.8" />
    <circle cx="20" cy="32" r="2" fill="white" opacity="0.7" />
    <circle cx="28" cy="32" r="2" fill="white" opacity="0.7" />
    
    {/* Connecting lines */}
    <path
      d="M20 24L20 30M28 24L28 30M24 28L20 30M24 28L28 30"
      stroke="white"
      strokeWidth="1.5"
      opacity="0.6"
    />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="aiGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Smart Team Management Icon
export const TeamManagementIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#teamGradient)" />
    
    {/* Central figure */}
    <circle cx="24" cy="20" r="4" fill="white" opacity="0.9" />
    <path
      d="M20 28C20 26 22 24 24 24C26 24 28 26 28 28L28 32H20V28Z"
      fill="white"
      opacity="0.9"
    />
    
    {/* Left figure */}
    <circle cx="16" cy="18" r="3" fill="white" opacity="0.8" />
    <path
      d="M13 26C13 24 15 22 16 22C17 22 19 24 19 26L19 30H13V26Z"
      fill="white"
      opacity="0.8"
    />
    
    {/* Right figure */}
    <circle cx="32" cy="18" r="3" fill="white" opacity="0.8" />
    <path
      d="M29 26C29 24 31 22 32 22C33 22 35 24 35 26L35 30H29V26Z"
      fill="white"
      opacity="0.8"
    />
    
    {/* Connecting lines */}
    <path
      d="M20 20L16 18M28 20L32 18"
      stroke="white"
      strokeWidth="1.5"
      opacity="0.6"
    />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="teamGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Real-time Analytics Icon
export const AnalyticsIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#analyticsGradient)" />
    
    {/* Bar chart */}
    <rect x="16" y="28" width="3" height="8" fill="white" opacity="0.9" />
    <rect x="21" y="24" width="3" height="12" fill="white" opacity="0.9" />
    <rect x="26" y="20" width="3" height="16" fill="white" opacity="0.9" />
    <rect x="31" y="16" width="3" height="20" fill="white" opacity="0.9" />
    
    {/* Data points */}
    <circle cx="17.5" cy="26" r="1.5" fill="white" opacity="0.7" />
    <circle cx="22.5" cy="22" r="1.5" fill="white" opacity="0.7" />
    <circle cx="27.5" cy="18" r="1.5" fill="white" opacity="0.7" />
    <circle cx="32.5" cy="14" r="1.5" fill="white" opacity="0.7" />
    
    {/* Connecting line */}
    <path
      d="M17.5 26L22.5 22L27.5 18L32.5 14"
      stroke="white"
      strokeWidth="2"
      opacity="0.8"
    />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="analyticsGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Lightning Fast Icon
export const LightningIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#lightningGradient)" />
    
    {/* Lightning bolt */}
    <path
      d="M20 12L16 24L22 24L18 36L28 24L22 24L26 12H20Z"
      fill="white"
      opacity="0.9"
    />
    
    {/* Speed lines */}
    <path
      d="M32 16L36 16M32 20L38 20M32 24L36 24M32 28L38 28M32 32L36 32"
      stroke="white"
      strokeWidth="1.5"
      opacity="0.6"
    />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="lightningGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Enterprise Security Icon
export const SecurityIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#securityGradient)" />
    
    {/* Shield */}
    <path
      d="M24 12L32 16V24C32 28 28 32 24 34C20 32 16 28 16 24V16L24 12Z"
      fill="white"
      opacity="0.9"
    />
    
    {/* Lock */}
    <rect x="20" y="22" width="8" height="6" rx="1" fill="white" opacity="0.8" />
    <path
      d="M22 22V20C22 18 23 17 24 17C25 17 26 18 26 20V22"
      stroke="white"
      strokeWidth="1.5"
      opacity="0.8"
    />
    
    {/* Security dots */}
    <circle cx="24" cy="26" r="1" fill="white" opacity="0.7" />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="securityGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Rapid Deployment Icon
export const DeploymentIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    {/* Background circle with gradient */}
    <circle cx="24" cy="24" r="20" fill="url(#deploymentGradient)" />
    
    {/* Rocket */}
    <path
      d="M24 12L28 20L24 18L20 20L24 12Z"
      fill="white"
      opacity="0.9"
    />
    <rect x="22" y="18" width="4" height="8" fill="white" opacity="0.9" />
    <path
      d="M20 26L16 30L24 28L32 30L28 26H20Z"
      fill="white"
      opacity="0.9"
    />
    
    {/* Exhaust flames */}
    <path
      d="M22 30L20 34M24 30L24 34M26 30L28 34"
      stroke="white"
      strokeWidth="2"
      opacity="0.7"
    />
    
    {/* Stars */}
    <circle cx="16" cy="16" r="1" fill="white" opacity="0.6" />
    <circle cx="32" cy="14" r="1" fill="white" opacity="0.6" />
    <circle cx="18" cy="32" r="1" fill="white" opacity="0.6" />
    
    {/* Gradient definition */}
    <defs>
      <linearGradient id="deploymentGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

// Additional icons for other features
export const SmartTaskIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    <circle cx="24" cy="24" r="20" fill="url(#taskGradient)" />
    
    {/* Task list */}
    <rect x="16" y="16" width="16" height="2" fill="white" opacity="0.9" />
    <rect x="16" y="20" width="12" height="2" fill="white" opacity="0.8" />
    <rect x="16" y="24" width="14" height="2" fill="white" opacity="0.8" />
    <rect x="16" y="28" width="10" height="2" fill="white" opacity="0.8" />
    
    {/* Checkmarks */}
    <path d="M30 17L32 19L34 17" stroke="white" strokeWidth="2" opacity="0.9" />
    <path d="M26 21L28 23L30 21" stroke="white" strokeWidth="2" opacity="0.8" />
    <path d="M28 25L30 27L32 25" stroke="white" strokeWidth="2" opacity="0.8" />
    <path d="M24 29L26 31L28 29" stroke="white" strokeWidth="2" opacity="0.8" />
    
    <defs>
      <linearGradient id="taskGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

export const TimeTrackingIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    <circle cx="24" cy="24" r="20" fill="url(#timeGradient)" />
    
    {/* Clock face */}
    <circle cx="24" cy="24" r="8" fill="white" opacity="0.1" stroke="white" strokeWidth="1" />
    
    {/* Clock hands */}
    <path d="M24 20L24 24L28 24" stroke="white" strokeWidth="2" opacity="0.9" />
    <path d="M24 24L30 24" stroke="white" strokeWidth="1.5" opacity="0.8" />
    
    {/* Time tracking dots */}
    <circle cx="24" cy="16" r="1" fill="white" opacity="0.7" />
    <circle cx="32" cy="24" r="1" fill="white" opacity="0.7" />
    <circle cx="24" cy="32" r="1" fill="white" opacity="0.7" />
    <circle cx="16" cy="24" r="1" fill="white" opacity="0.7" />
    
    <defs>
      <linearGradient id="timeGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);

export const GlobalCollaborationIcon: React.FC<FeatureIconProps> = ({ className = "", size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    <circle cx="24" cy="24" r="20" fill="url(#globalGradient)" />
    
    {/* Globe */}
    <circle cx="24" cy="24" r="10" fill="white" opacity="0.1" stroke="white" strokeWidth="1" />
    
    {/* Latitude lines */}
    <path d="M14 24H34" stroke="white" strokeWidth="1" opacity="0.6" />
    <path d="M18 18C18 18 22 20 24 20C26 20 30 18 30 18" stroke="white" strokeWidth="1" opacity="0.6" />
    <path d="M18 30C18 30 22 28 24 28C26 28 30 30 30 30" stroke="white" strokeWidth="1" opacity="0.6" />
    
    {/* Longitude lines */}
    <path d="M24 14V34" stroke="white" strokeWidth="1" opacity="0.6" />
    <path d="M20 16C20 16 22 20 24 20C26 20 28 16 28 16" stroke="white" strokeWidth="1" opacity="0.6" />
    <path d="M20 32C20 32 22 28 24 28C26 28 28 32 28 32" stroke="white" strokeWidth="1" opacity="0.6" />
    
    {/* Connection nodes */}
    <circle cx="16" cy="16" r="2" fill="white" opacity="0.8" />
    <circle cx="32" cy="16" r="2" fill="white" opacity="0.8" />
    <circle cx="16" cy="32" r="2" fill="white" opacity="0.8" />
    <circle cx="32" cy="32" r="2" fill="white" opacity="0.8" />
    
    <defs>
      <linearGradient id="globalGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#8B5CF6" />
        <stop offset="50%" stopColor="#6366F1" />
        <stop offset="100%" stopColor="#3B82F6" />
      </linearGradient>
    </defs>
  </svg>
);
