import React from 'react';
import {
  AIScaffoldingIcon,
  TeamManagementIcon,
  AnalyticsIcon,
  LightningIcon,
  SecurityIcon,
  DeploymentIcon,
  SmartTaskIcon,
  TimeTrackingIcon,
  GlobalCollaborationIcon
} from './feature-icons';

/**
 * Feature Icons Demo Component
 * 
 * This component showcases all the custom feature icons for testing
 * and demonstration purposes.
 */
const FeatureIconsDemo: React.FC = () => {
  const icons = [
    { name: 'AI Project Scaffolding', icon: AIScaffoldingIcon },
    { name: 'Smart Team Management', icon: TeamManagementIcon },
    { name: 'Real-time Analytics', icon: AnalyticsIcon },
    { name: 'Lightning Fast', icon: LightningIcon },
    { name: 'Enterprise Security', icon: SecurityIcon },
    { name: 'Rapid Deployment', icon: DeploymentIcon },
    { name: 'Smart Task Management', icon: SmartTaskIcon },
    { name: 'Time Tracking', icon: TimeTrackingIcon },
    { name: 'Global Collaboration', icon: GlobalCollaborationIcon }
  ];

  return (
    <div className="p-8 space-y-8">
      <h1 className="text-3xl font-bold mb-8">DevSimDienst Custom Feature Icons</h1>
      
      {/* Icon Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        {icons.map((item, index) => (
          <div key={index} className="flex flex-col items-center space-y-4 p-6 border rounded-lg bg-background/50">
            <div className="flex items-center justify-center w-16 h-16">
              <item.icon size={32} />
            </div>
            <h3 className="text-lg font-semibold text-center">{item.name}</h3>
            <div className="flex space-x-2">
              <item.icon size={16} />
              <item.icon size={24} />
              <item.icon size={32} />
            </div>
          </div>
        ))}
      </div>

      {/* Size Comparison */}
      <div className="space-y-4">
        <h2 className="text-2xl font-bold">Size Comparison</h2>
        <div className="flex items-center space-x-8">
          <div className="flex flex-col items-center space-y-2">
            <span className="text-sm font-medium">Small (16px)</span>
            <AIScaffoldingIcon size={16} />
          </div>
          <div className="flex flex-col items-center space-y-2">
            <span className="text-sm font-medium">Medium (24px)</span>
            <AIScaffoldingIcon size={24} />
          </div>
          <div className="flex flex-col items-center space-y-2">
            <span className="text-sm font-medium">Large (32px)</span>
            <AIScaffoldingIcon size={32} />
          </div>
          <div className="flex flex-col items-center space-y-2">
            <span className="text-sm font-medium">Extra Large (48px)</span>
            <AIScaffoldingIcon size={48} />
          </div>
        </div>
      </div>

      {/* Design Features */}
      <div className="space-y-4">
        <h2 className="text-2xl font-bold">Design Features</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-2">
            <h3 className="text-lg font-semibold">Consistent Design Language</h3>
            <ul className="text-sm text-muted-foreground space-y-1">
              <li>• Circular background with gradient</li>
              <li>• Purple to blue gradient scheme</li>
              <li>• White icons with opacity variations</li>
              <li>• Scalable SVG format</li>
            </ul>
          </div>
          <div className="space-y-2">
            <h3 className="text-lg font-semibold">Technical Features</h3>
            <ul className="text-sm text-muted-foreground space-y-1">
              <li>• TypeScript support</li>
              <li>• Customizable size prop</li>
              <li>• CSS class support</li>
              <li>• Consistent 48x48 viewBox</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FeatureIconsDemo;
