
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useScrollAnimation, useStaggeredScrollAnimation } from '@/hooks/useScrollAnimation';
import { 
  MessageSquare, 
  CheckCircle,
  ArrowRight,
  Sparkles
} from 'lucide-react';
import { Link } from 'react-router-dom';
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
} from '@/components/ui/feature-icons';

const Features = () => {
  const { t } = useTranslation();
  
  // Scroll animation hooks
  const heroRef = useScrollAnimation();
  const aiSectionRef = useScrollAnimation();
  const teamSectionRef = useScrollAnimation();
  const featuresGridRef = useScrollAnimation();
  
  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20">
      {/* Hero Section */}
      <section className="py-20 lg:py-32 bg-gradient-to-b from-slate-800 to-slate-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16 scroll-fade-in" ref={heroRef}>
            <Badge variant="secondary" className="mb-6 px-4 py-1.5 text-sm font-medium bg-white/10 text-white border-white/20 backdrop-blur-sm">
              <Sparkles className="w-4 h-4 mr-2" />
              Features
            </Badge>
            <h1 className="text-4xl md:text-6xl font-bold tracking-tight mb-6 text-white">
              Everything you need to succeed
            </h1>
            <p className="text-xl text-white/90 max-w-3xl mx-auto">
              Powerful features designed to streamline your workflow and boost productivity
            </p>
          </div>
        </div>
      </section>

      {/* Main Features */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center mb-20 scroll-slide-left" ref={aiSectionRef}>
            <div>
              <div className="w-24 h-24 flex items-center justify-center mb-6 group">
                <AIScaffoldingIcon size={56} className="transition-all duration-500 group-hover:scale-110 group-hover:rotate-3" />
              </div>
              <h2 className="text-3xl md:text-4xl font-bold mb-6">
                {t('features.aiScaffolding.title')}
              </h2>
              <p className="text-lg text-muted-foreground mb-6">
                {t('features.aiScaffolding.description')}
              </p>
              <ul className="space-y-3 mb-8">
                {t('features.aiScaffolding.features', { returnObjects: true }).map((feature: string, index: number) => (
                  <li key={index} className="flex items-center text-muted-foreground">
                    <CheckCircle className="w-5 h-5 text-green-500 mr-3 flex-shrink-0" />
                    {feature}
                  </li>
                ))}
              </ul>
            </div>
            <div className="bg-gradient-to-br from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20 rounded-2xl p-8 border hover:shadow-lg transition-all duration-300 hover:scale-[1.02]">
              <div className="space-y-4">
                <div className="bg-white dark:bg-gray-800 rounded-lg p-4 shadow-sm hover:shadow-md transition-all duration-200 hover:scale-[1.02]">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium">{t('features.aiScaffolding.demo.projectStructure')}</span>
                    <Badge variant="secondary" className="animate-pulse">AI</Badge>
                  </div>
                  <div className="text-sm text-muted-foreground">
                    ✅ {t('features.aiScaffolding.demo.phasesIdentified')}<br/>
                    ✅ {t('features.aiScaffolding.demo.tasksCreated')}<br/>
                    ✅ {t('features.aiScaffolding.demo.timelineOptimized')}
                  </div>
                </div>
                <div className="bg-white dark:bg-gray-800 rounded-lg p-4 shadow-sm hover:shadow-md transition-all duration-200 hover:scale-[1.02]">
                  <div className="text-sm font-medium mb-1">{t('features.aiScaffolding.demo.phase1')}</div>
                  <div className="text-xs text-muted-foreground">{t('features.aiScaffolding.demo.phase1Details')}</div>
                </div>
                <div className="bg-white dark:bg-gray-800 rounded-lg p-4 shadow-sm hover:shadow-md transition-all duration-200 hover:scale-[1.02]">
                  <div className="text-sm font-medium mb-1">{t('features.aiScaffolding.demo.phase2')}</div>
                  <div className="text-xs text-muted-foreground">{t('features.aiScaffolding.demo.phase2Details')}</div>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center mb-20 scroll-slide-right" ref={teamSectionRef}>
            <div className="lg:order-2">
              <div className="w-24 h-24 flex items-center justify-center mb-6">
                <TeamManagementIcon size={56} />
              </div>
              <h2 className="text-3xl md:text-4xl font-bold mb-6">
                {t('features.teamChat.title')}
              </h2>
              <p className="text-lg text-muted-foreground mb-6">
                {t('features.teamChat.description')}
              </p>
              <ul className="space-y-3 mb-8">
                {t('features.teamChat.features', { returnObjects: true }).map((feature: string, index: number) => (
                  <li key={index} className="flex items-center text-muted-foreground">
                    <CheckCircle className="w-5 h-5 text-green-500 mr-3 flex-shrink-0" />
                    {feature}
                  </li>
                ))}
              </ul>
            </div>
            <div className="lg:order-1 bg-gradient-to-br from-blue-50 to-purple-50 dark:from-blue-950/20 dark:to-purple-950/20 rounded-2xl p-8 border hover:shadow-lg transition-all duration-300 hover:scale-[1.02]">
              <div className="space-y-4">
                <div className="bg-white dark:bg-gray-800 rounded-lg p-3 shadow-sm hover:shadow-md transition-all duration-200 hover:scale-[1.02]">
                  <div className="flex items-center space-x-2 mb-2">
                    <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-xs font-bold animate-pulse">JS</div>
                    <span className="text-sm font-medium">{t('features.teamChat.demo.userName')}</span>
                    <Badge variant="outline" className="text-xs">{t('features.teamChat.demo.userRole')}</Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">{t('features.teamChat.demo.userMessage')}</p>
                </div>
                <div className="bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg p-3 shadow-sm text-white hover:shadow-lg transition-all duration-300 hover:scale-[1.02]">
                  <div className="flex items-center space-x-2 mb-2">
                    <AIScaffoldingIcon size={40} className="transition-all duration-300 hover:scale-110 animate-pulse" />
                    <span className="text-sm font-medium">{t('features.teamChat.demo.aiAssistant')}</span>
                  </div>
                  <p className="text-sm">{t('features.teamChat.demo.aiResponse')}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="py-20 bg-white dark:bg-gray-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              All Features
            </h2>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
              Discover all the powerful features that make DevSimDienst the ultimate project management solution
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8" ref={featuresGridRef}>
            {[
              {
                icon: SmartTaskIcon,
                title: t('features.featureGrid.smartTaskManagement.title'),
                description: t('features.featureGrid.smartTaskManagement.description')
              },
              {
                icon: TeamManagementIcon,
                title: t('features.featureGrid.roleBasedPermissions.title'),
                description: t('features.featureGrid.roleBasedPermissions.description')
              },
              {
                icon: AnalyticsIcon,
                title: t('features.featureGrid.advancedAnalytics.title'),
                description: t('features.featureGrid.advancedAnalytics.description')
              },
              {
                icon: TimeTrackingIcon,
                title: t('features.featureGrid.timeTracking.title'),
                description: t('features.featureGrid.timeTracking.description')
              },
              {
                icon: GlobalCollaborationIcon,
                title: t('features.featureGrid.globalCollaboration.title'),
                description: t('features.featureGrid.globalCollaboration.description')
              },
              {
                icon: SecurityIcon,
                title: t('features.featureGrid.enterpriseSecurity.title'),
                description: t('features.featureGrid.enterpriseSecurity.description')
              }
            ].map((feature, index) => (
              <Card key={index} className="hover:shadow-lg transition-all duration-300 hover:scale-105 border">
                <CardHeader>
                  <div className="w-20 h-20 flex items-center justify-center mb-4">
                    <feature.icon size={48} />
                  </div>
                  <CardTitle className="text-xl">{feature.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription className="text-base">
                    {feature.description}
                  </CardDescription>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-gradient-to-r from-blue-600 to-purple-600">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-6">
            {t('features.cta.title')}
          </h2>
          <p className="text-xl text-blue-100 mb-8 max-w-2xl mx-auto">
            {t('features.cta.subtitle')}
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link to="/register">
              <Button 
                size="lg" 
                variant="secondary"
                className="px-8 py-3 text-lg font-semibold bg-white text-blue-600 hover:bg-gray-100 shadow-lg"
              >
                {t('features.cta.startTrial')}
                <ArrowRight className="ml-2 h-5 w-5" />
              </Button>
            </Link>
            <Link to="/pricing">
              <Button 
                size="lg" 
                variant="outline"
                className="px-8 py-3 text-lg border-2 border-white text-white hover:bg-white/10"
              >
                {t('features.cta.viewPricing')}
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Features;
