import React from 'react';
import Logo from './logo';

/**
 * Logo Demo Component
 * 
 * This component showcases all the different logo variants and sizes
 * for testing and demonstration purposes.
 */
const LogoDemo: React.FC = () => {
  return (
    <div className="p-8 space-y-8">
      <h1 className="text-3xl font-bold mb-8">DevSimDienst Logo Variants</h1>
      
      {/* Default Variant */}
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Default Variant</h2>
        <div className="flex items-center space-x-8">
          <Logo size="sm" />
          <Logo size="md" />
          <Logo size="lg" />
          <Logo size="xl" />
        </div>
      </div>

      {/* Full Variant */}
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Full Variant</h2>
        <div className="flex items-center space-x-8">
          <Logo size="sm" variant="full" />
          <Logo size="md" variant="full" />
          <Logo size="lg" variant="full" />
          <Logo size="xl" variant="full" />
        </div>
      </div>

      {/* Minimal Variant */}
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Minimal Variant (Icon Only)</h2>
        <div className="flex items-center space-x-8">
          <Logo size="sm" variant="minimal" />
          <Logo size="md" variant="minimal" />
          <Logo size="lg" variant="minimal" />
          <Logo size="xl" variant="minimal" />
        </div>
      </div>

      {/* Without Text */}
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Without Text</h2>
        <div className="flex items-center space-x-8">
          <Logo size="sm" showText={false} />
          <Logo size="md" showText={false} />
          <Logo size="lg" showText={false} />
          <Logo size="xl" showText={false} />
        </div>
      </div>

      {/* Hover Effects Demo */}
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Hover Effects (hover over logos)</h2>
        <div className="flex items-center space-x-8">
          <Logo size="md" />
          <Logo size="md" variant="full" />
          <Logo size="md" variant="minimal" />
        </div>
      </div>
    </div>
  );
};

export default LogoDemo;
