
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useScrollAnimation, useStaggeredScrollAnimation } from '@/hooks/useScrollAnimation';
import { 
  CheckCircle,
  ArrowRight,
  Sparkles
} from 'lucide-react';
import {
  AIScaffoldingIcon,
  TeamManagementIcon,
  AnalyticsIcon,
  LightningIcon,
  SecurityIcon,
  DeploymentIcon
} from '@/components/ui/feature-icons';

const Landing = () => {
  const { t } = useTranslation();
  
  // Scroll animation hooks
  const heroRef = useScrollAnimation();
  const featuresRef = useScrollAnimation();
  const statsRef = useScrollAnimation();
  const ctaRef = useScrollAnimation();
  
  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20">
      {/* Hero Section */}
      <section className="relative overflow-hidden py-20 lg:py-32">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center scroll-fade-in" ref={heroRef}>
            <Badge variant="secondary" className="mb-6 px-4 py-1.5 text-sm font-medium bg-gradient-to-r from-purple-100 to-pink-100 text-purple-700 border-purple-200 animate-pulse">
              <Sparkles className="w-4 h-4 mr-2 animate-spin" />
              {t('landing.hero.badge')}
            </Badge>
            <h1 className="text-4xl md:text-6xl lg:text-7xl font-bold tracking-tight mb-6">
              <span className="bg-gradient-to-r from-purple-600 via-pink-600 to-orange-500 bg-clip-text text-transparent animate-pulse">
                {t('landing.hero.title')}
              </span>
              <br />
              <span className="text-foreground">{t('landing.hero.subtitle')}</span>
            </h1>
            <p className="text-xl text-muted-foreground max-w-3xl mx-auto mb-8 leading-relaxed">
              {t('landing.hero.description')}
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
              <Link to="/register">
                <Button 
                  size="lg" 
                  className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white px-8 py-3 text-lg font-semibold shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105"
                >
                  {t('landing.hero.cta')}
                  <ArrowRight className="ml-2 h-5 w-5" />
                </Button>
              </Link>
              <Link to="/features">
                <Button variant="outline" size="lg" className="px-8 py-3 text-lg border-2 hover:bg-muted transition-all duration-300 hover:scale-105 hover:shadow-lg">
                  {t('landing.hero.learnMore')}
                </Button>
              </Link>
            </div>
          </div>
        </div>
        
        {/* Animated background elements */}
        <div className="absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute top-1/4 left-1/4 w-72 h-72 bg-purple-500/10 rounded-full blur-3xl animate-pulse"></div>
          <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-pink-500/10 rounded-full blur-3xl animate-pulse delay-1000"></div>
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-48 h-48 bg-blue-500/5 rounded-full blur-2xl animate-pulse delay-500"></div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 bg-muted/30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16 scroll-fade-in" ref={featuresRef}>
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              All Features
            </h2>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
              Discover all the powerful features that make DevSimDienst the ultimate project management solution
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                icon: AIScaffoldingIcon,
                title: t('landing.featureCards.aiScaffolding.title'),
                description: t('landing.featureCards.aiScaffolding.description')
              },
              {
                icon: TeamManagementIcon,
                title: t('landing.featureCards.teamManagement.title'),
                description: t('landing.featureCards.teamManagement.description')
              },
              {
                icon: AnalyticsIcon,
                title: t('landing.featureCards.analytics.title'),
                description: t('landing.featureCards.analytics.description')
              },
              {
                icon: LightningIcon,
                title: t('landing.featureCards.speed.title'),
                description: t('landing.featureCards.speed.description')
              },
              {
                icon: SecurityIcon,
                title: t('landing.featureCards.security.title'),
                description: t('landing.featureCards.security.description')
              },
              {
                icon: DeploymentIcon,
                title: t('landing.featureCards.deployment.title'),
                description: t('landing.featureCards.deployment.description')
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

      {/* Stats Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 text-center scroll-fade-in" ref={statsRef}>
            {[
              { number: "10,000+", label: t('landing.stats.projectsCreated') },
              { number: "500+", label: t('landing.stats.teamsUsing') },
              { number: "99.9%", label: t('landing.stats.uptimeGuarantee') }
            ].map((stat, index) => (
              <div key={index} className="space-y-2 hover:scale-105 transition-all duration-300">
                <div className="text-4xl md:text-5xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent animate-pulse">
                  {stat.number}
                </div>
                <div className="text-lg text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-gradient-to-r from-purple-600 to-pink-600">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center scroll-fade-in" ref={ctaRef}>
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-6">
            {t('landing.cta.title')}
          </h2>
          <p className="text-xl text-purple-100 mb-8 max-w-2xl mx-auto">
            {t('landing.cta.description')}
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link to="/register">
              <Button 
                size="lg" 
                variant="secondary"
                className="px-8 py-3 text-lg font-semibold bg-white text-purple-600 hover:bg-gray-100 shadow-lg"
              >
                Get Started Free
                <ArrowRight className="ml-2 h-5 w-5" />
              </Button>
            </Link>
            <Link to="/pricing">
              <Button 
                size="lg" 
                variant="outline"
                className="px-8 py-3 text-lg border-2 border-white text-white hover:bg-white/10"
              >
                View Pricing
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Landing;
