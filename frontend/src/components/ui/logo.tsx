import React from 'react';
import { cn } from '@/lib/utils';

/**
 * Custom Logo Component for DevSimDienst
 * 
 * This component creates a modern, scalable logo that represents the DevSimDienst brand.
 * The logo combines development and simulation concepts with a clean, professional design.
 * 
 * Features:
 * - Scalable SVG-based design
 * - Gradient color scheme with purple and blue tones
 * - Hover animations and transitions
 * - Responsive sizing
 * - Dark/light theme compatibility
 */
interface LogoProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showText?: boolean;
  className?: string;
  variant?: 'default' | 'minimal' | 'full';
}

const Logo: React.FC<LogoProps> = ({ 
  size = 'md', 
  showText = true, 
  className,
  variant = 'default' 
}) => {
  // Size mappings for different logo variants
  const sizeMap = {
    sm: { icon: 16, text: 'text-sm' },
    md: { icon: 24, text: 'text-lg' },
    lg: { icon: 32, text: 'text-xl' },
    xl: { icon: 40, text: 'text-2xl' }
  };

  const currentSize = sizeMap[size];

  // Logo icon component
  const LogoIcon = () => (
    <svg
      width={currentSize.icon}
      height={currentSize.icon}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="transition-all duration-500 group-hover:scale-110 group-hover:rotate-3"
    >
      {/* Background circle with gradient */}
      <circle
        cx="24"
        cy="24"
        r="22"
        fill="url(#logoGradient)"
        className="drop-shadow-lg"
      />
      
      {/* Code brackets symbol */}
      <path
        d="M16 14L12 24L16 34M32 14L36 24L32 34"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="opacity-90"
      />
      
      {/* Central dot representing simulation/processing */}
      <circle
        cx="24"
        cy="24"
        r="4"
        fill="white"
        className="opacity-80"
      />
      
      {/* Small connecting dots */}
      <circle cx="20" cy="20" r="1.5" fill="white" className="opacity-60" />
      <circle cx="28" cy="20" r="1.5" fill="white" className="opacity-60" />
      <circle cx="20" cy="28" r="1.5" fill="white" className="opacity-60" />
      <circle cx="28" cy="28" r="1.5" fill="white" className="opacity-60" />
      
      {/* Gradient definition */}
      <defs>
        <linearGradient id="logoGradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#8B5CF6" />
          <stop offset="50%" stopColor="#6366F1" />
          <stop offset="100%" stopColor="#3B82F6" />
        </linearGradient>
      </defs>
    </svg>
  );

  // Minimal variant (icon only)
  if (variant === 'minimal') {
    return (
      <div className={cn("flex items-center justify-center", className)}>
        <LogoIcon />
      </div>
    );
  }

  // Full variant with enhanced styling
  if (variant === 'full') {
    return (
      <div className={cn("flex items-center space-x-3 group cursor-pointer", className)}>
        <LogoIcon />
        {showText && (
          <div className="flex flex-col">
            <span className={cn(
              "font-bold bg-gradient-to-r from-purple-600 via-indigo-600 to-blue-600 bg-clip-text text-transparent",
              currentSize.text
            )}>
              DevSim
            </span>
            <span className={cn(
              "font-medium text-muted-foreground",
              size === 'sm' ? 'text-xs' : 'text-sm'
            )}>
              Dienst
            </span>
          </div>
        )}
      </div>
    );
  }

  // Default variant
  return (
    <div className={cn("flex items-center space-x-2 group cursor-pointer", className)}>
      <LogoIcon />
      {showText && (
        <span className={cn(
          "font-bold bg-gradient-to-r from-purple-600 via-indigo-600 to-blue-600 bg-clip-text text-transparent transition-all duration-300 group-hover:from-purple-700 group-hover:via-indigo-700 group-hover:to-blue-700",
          currentSize.text
        )}>
          DevSimDienst
        </span>
      )}
    </div>
  );
};

export default Logo;
