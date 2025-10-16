import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { useAuth } from '@/contexts/AuthContext';
import { Project } from '@/types';
import { Plus, Search, Calendar, Users, BarChart3, Clock, ArrowRight, Target } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import CreateProjectModal from '@/components/Dashboard/CreateProjectModal';
import PhaseConfigurationModal from '@/components/Dashboard/PhaseConfigurationModal';
import { Invitations } from '@/components/Project/Invitations';
import { NotificationBell } from '@/components/NotificationBell';
import { DashboardMetrics } from '@/types';

const Dashboard = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [searchQuery, setSearchQuery] = useState('');
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isPhaseConfigOpen, setIsPhaseConfigOpen] = useState(false);
  const [pendingProject, setPendingProject] = useState<any>(null);

  // Initialize with empty projects array - will be populated by user actions
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [dashboardMetrics, setDashboardMetrics] = useState<DashboardMetrics | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setIsLoading(true);
        const [projectsData, metricsData] = await Promise.all([
          api.getProjects(),
          api.getDashboardMetrics()
        ]);

        // Normalize subPhases for each project > phase
        const normalizedProjects = (projectsData || []).map((project: any) => {
          const normalizedPhases = (project.phases || []).map((phase: any) => ({
            ...phase,
            subPhases: phase.subPhases ?? phase.subphases ?? [],
          }));
          return {
            ...project,
            phases: normalizedPhases,
          };
        });

        setProjects(normalizedProjects);
        setDashboardMetrics(metricsData);
      } catch (err) {
        console.error('Error loading dashboard data:', err);
        toast({
          title: t('dashboard.errors.loadFailed'),
          description: t('dashboard.errors.loadFailedDescription'),
          variant: 'destructive',
        });
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, []);

  const filteredProjects = projects.filter(project =>
    project.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    project.description.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleProjectCreate = async (projectData: {
    name: string;
    description: string;
    isTeamProject: boolean;
    useAIScaffolding: boolean;
    creationMode: 'manual' | 'ai';
    teamRole?: 'owner' | 'team_lead' | 'project_manager' | 'member';
  }) => {
    if (projectData.creationMode === 'manual') {
      // Store temporary data and show phase config modal
      setPendingProject(projectData);
      setIsPhaseConfigOpen(true);
    } else {
      // Direct AI-based project creation
      try {
        const createdProject = await api.createProject({
          name: projectData.name,
          description: projectData.description,
          isTeamProject: projectData.isTeamProject,
          status: "planning",
          phases: [], 
          team_role: projectData.teamRole || 'owner',
        });

        // Attach owner/team manually for frontend view
        createdProject.owner = user!;
        if (projectData.isTeamProject) {
          createdProject.team = [{
            user_id: user!.id,
            role: projectData.teamRole || 'owner',
            user: {
              id: user!.id,
              name: user!.name,
              email: user!.email,
              avatar: user!.avatar
            }
          }];
        }

        setProjects(prev => [createdProject, ...prev]);
        setIsCreateModalOpen(false);
        
        toast({
          title: "Project created successfully!",
          description: `${projectData.name} has been created${projectData.useAIScaffolding ? ' with AI scaffolding' : ''}.`,
        });
      } catch (error) {
        console.error("AI project creation failed:", error);
        toast({
          title: 'Failed to create project',
          description: 'Unable to create project. Please try again.',
          variant: 'destructive',
        });
      }
    }
  };
  
  const handlePhaseConfigurationComplete = async (phases: any[]) => {
    if (!pendingProject) return;

    try {
      const payload = {
        name: pendingProject.name,
        description: pendingProject.description,
        status: 'planning',
        is_team_project: pendingProject.isTeamProject, 
        team_role: pendingProject.teamRole || 'owner',
        phases: phases.map((phase: any, i: number) => ({
          name: phase.name,
          description: phase.description ?? '',
          order: typeof phase.order === 'number' ? phase.order : i + 1,
          status: phase.status ?? 'pending',
          start_date: phase.startDate ?? null,
          end_date: phase.endDate ?? null,
          sub_phases: (phase.subPhases ?? []).map((sub: any, j: number) => ({
            name: sub.name,
            description: sub.description ?? '',
            order: typeof sub.order === 'number' ? sub.order : j + 1,
            status: sub.status ?? 'pending',
          }))
        }))
      };

      // Debug logging
      console.log('🔍 FRONTEND DEBUG - Project Creation Payload:', {
        projectName: pendingProject.name,
        phasesCount: phases.length,
        phases: phases,
        payload: payload,
        payloadPhases: payload.phases
      });

      const createdProject = await api.createProject(payload);
      setProjects(prev => [createdProject, ...prev]);
      
      toast({
        title: "Project created successfully!",
        description: `${pendingProject.name} has been created with manual phase configuration.`,
      });
    } catch (err) {
      console.error(err);
      toast({
        title: 'Failed to create project',
        description: 'Unable to create project. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setPendingProject(null);
      setIsPhaseConfigOpen(false);
      setIsCreateModalOpen(false);
    }
  };

  const getStatusColor = (status: Project['status']) => {
    switch (status) {
      case 'active': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'planning': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'on_hold': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'completed': return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const getStatusText = (status: Project['status']) => {
    switch (status) {
      case 'active': return 'Active';
      case 'planning': return 'Planning';
      case 'on_hold': return 'On Hold';
      case 'completed': return 'Completed';
      default: return 'Unknown';
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20">
        <div className="p-10 text-center text-muted-foreground">
          Loading your projects...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20">
      {/* Header */}
      <div className="bg-background/50 backdrop-blur border-b border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex justify-between items-start">
            <div>
              <h1 className="text-3xl font-bold text-foreground">
                {t('dashboard.welcome')}, {user?.name}!
              </h1>
              <p className="text-muted-foreground mt-2">
                {t('dashboard.subtitle')}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <NotificationBell />
              <Button
                onClick={() => setIsCreateModalOpen(true)}
                className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
              >
                <Plus className="w-4 h-4 mr-2" />
                {t('dashboard.createProject')}
              </Button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          {[
            { 
              title: t('dashboard.metrics.totalProjects'), 
              value: dashboardMetrics?.totalProjects?.toString() || projects.length.toString(), 
              icon: BarChart3,
              color: "from-blue-500 to-purple-500"
            },
            { 
              title: t('dashboard.metrics.activeProjects'), 
              value: dashboardMetrics?.activeProjects?.toString() || projects.filter(p => p.status === 'active').length.toString(), 
              icon: Clock,
              color: "from-green-500 to-blue-500"
            },
            { 
              title: t('dashboard.metrics.totalTasks'), 
              value: dashboardMetrics?.totalTasks?.toString() || "0", 
              icon: Target,
              color: "from-purple-500 to-pink-500"
            },
            { 
              title: t('dashboard.metrics.totalTimeLogged'), 
              value: dashboardMetrics ? `${Math.round(dashboardMetrics.totalTimeLogged / 60)}h` : "0h", 
              icon: Calendar,
              color: "from-orange-500 to-red-500"
            }
          ].map((stat, index) => (
            <Card key={index} className="border-0 bg-background/50 backdrop-blur hover:shadow-lg transition-all duration-200">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">{stat.title}</p>
                    <p className="text-3xl font-bold text-foreground">{stat.value}</p>
                  </div>
                  <div className={`w-12 h-12 rounded-lg bg-gradient-to-br ${stat.color} flex items-center justify-center`}>
                    <stat.icon className="w-6 h-6 text-white" />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Invitations Section */}
        <div className="mb-8">
          <Invitations />
        </div>

        {/* Projects Section */}
        <div className="space-y-6">
          <div className="flex justify-between items-center">
            <h2 className="text-2xl font-bold text-foreground">{t('dashboard.yourProjects')}</h2>
            <div className="flex items-center space-x-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input
                  placeholder={t('dashboard.searchProjects')}
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10 w-64"
                />
              </div>
            </div>
          </div>

          {filteredProjects.length === 0 ? (
            <Card className="border-0 bg-background/50 backdrop-blur">
              <CardContent className="p-12 text-center">
                <div className="w-16 h-16 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Plus className="w-8 h-8 text-white" />
                </div>
                <h3 className="text-xl font-semibold text-foreground mb-2">{t('dashboard.noProjectsFound')}</h3>
                <p className="text-muted-foreground mb-6">
                  {searchQuery ? t('dashboard.adjustSearchTerms') : t('dashboard.createFirstProject')}
                </p>
                {!searchQuery && (
                  <Button
                    onClick={() => setIsCreateModalOpen(true)}
                    className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    Create Your First Project
                  </Button>
                )}
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredProjects.map((project) => (
                <Card key={project.id} className="border-0 bg-background/50 backdrop-blur hover:shadow-lg transition-all duration-200 hover:scale-105">
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start">
                      <CardTitle className="text-lg font-semibold">{project.name}</CardTitle>
                      <Badge className={getStatusColor(project.status)}>
                        {getStatusText(project.status)}
                      </Badge>
                    </div>
                    <CardDescription className="text-sm text-muted-foreground line-clamp-2">
                      {project.description}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-4 text-sm text-muted-foreground">
                        <div className="flex items-center">
                          <Calendar className="w-4 h-4 mr-1" />
                          {new Date(project.updatedAt).toLocaleDateString()}
                        </div>
                        {project.isTeamProject && (
                          <div className="flex items-center">
                            <Users className="w-4 h-4 mr-1" />
                            Team
                          </div>
                        )}
                      </div>
                      <Link to={`/project/${project.id}`} state={{ project }}>
                        <Button variant="ghost" size="sm" className="hover:bg-primary/10">
                          View <ArrowRight className="w-4 h-4 ml-1" />
                        </Button>
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>

      <CreateProjectModal 
        open={isCreateModalOpen} 
        onOpenChange={setIsCreateModalOpen}
        onProjectCreate={handleProjectCreate}
      />

      <PhaseConfigurationModal
        open={isPhaseConfigOpen}
        onOpenChange={setIsPhaseConfigOpen}
        projectName={pendingProject?.name || ''}
        onConfigurationComplete={handlePhaseConfigurationComplete}
      />
    </div>
  );
};

export default Dashboard;
