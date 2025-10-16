import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Progress } from '@/components/ui/progress';
import { useAuth } from '@/contexts/AuthContext';
import { Project, Task, Phase } from '@/types';
import { Calendar, Users, BarChart3, Settings, Brain, Lock } from 'lucide-react';
import TaskBoard from '@/components/Project/TaskBoard';
import TeamChat from '@/components/Project/TeamChat';
import AIAssistant from '@/components/Project/AIAssistant';
import ProjectSettings from '@/components/Project/ProjectSettings';
import TimeTracking from '@/components/Project/TimeTracking';
import Analytics from '@/components/Project/Analytics';
import SmartTaskManagement from '@/components/Project/SmartTaskManagement';
import { 
  useProjectRole, 
  parseTeamMembers, 
  canAccessAI, 
  getPermissionMessage,
  shouldShowGatedContent 
} from '@/lib/utils';
import { api } from '@/lib/api';

const ProjectDetail = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [phases, setPhases] = useState<Phase[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [isAIAssistantOpen, setIsAIAssistantOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [teamMembers, setTeamMembers] = useState<any[]>([]);
  const [activeTab, setActiveTab] = useState<string>(() => {
    // Try to get the active tab from localStorage, default to "overview"
    const savedTab = localStorage.getItem(`project-${id}-active-tab`);
    // Validate that the saved tab is a valid tab value
    const validTabs = ["overview", "tasks", "time-tracking", "smart-management", "team", "chat", "analytics"];
    return validTabs.includes(savedTab || "") ? savedTab : "overview";
  });

  const fetchProject = useCallback(async () => {
    if (!id) return;
    
    setIsLoading(true);
    setError(null);
    
    try {
      const data = await api.getProject(id);
      
      // Normalize phases
      const normalizedPhases = (data.phases || []).map((phase: any) => {
        const subPhases = phase.subPhases ?? phase.subphases ?? [];
        return { ...phase, subPhases };
      });

      // Normalize tasks to convert snake_case to camelCase
      const normalizedTasks = (data.tasks || []).map((task: any) => ({
        ...task,
        projectId: task.project_id,
        phaseId: task.phase_id,
        subPhaseId: task.subphase_id,
        assignedTo: task.assigned_to,
        createdAt: task.created_at,
        updatedAt: task.updated_at,
        dueDate: task.due_date
      }));

      // Parse team members for new response format
      const parsedTeamMembers = parseTeamMembers(data.team || []);
      setTeamMembers(parsedTeamMembers);

      const normalizedProject = {
        ...data,
        phases: normalizedPhases,
        team: parsedTeamMembers,
      };

      setProject(normalizedProject);
      setPhases(normalizedPhases);
      setTasks(normalizedTasks);
    } catch (err) {
      console.error('Failed to fetch project:', err);
      setError('Failed to load project. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchProject();
  }, [fetchProject]);



  // Get project role information
  const roleInfo = useProjectRole(teamMembers, user?.id || null, isLoading, error);

  if (isLoading) {
    return <div className="p-10 text-center text-muted-foreground">Loading project...</div>;
  }

  if (error || !project) {
    return (
      <div className="p-10 text-center">
        <div className="text-muted-foreground mb-4">
          {error || 'Project not found'}
        </div>
        <Button onClick={fetchProject} variant="outline">
          Try Again
        </Button>
      </div>
    );
  }

  const handleTaskUpdate = async (taskId: string, updates: Partial<Task>) => {
    try {
      // Send update to backend
      await api.updateTask(project!.id, taskId, {
        title: updates.title,
        description: updates.description,
        status: updates.status,
        priority: updates.priority,
        due_date: updates.dueDate,
        phase_id: updates.phaseId,
        subphase_id: updates.subPhaseId,
        assigned_to_id: updates.assignedTo?.id
      });

      // Update local state optimistically
      setTasks(prevTasks =>
        prevTasks.map(task =>
          task.id === taskId
            ? { ...task, ...updates, updatedAt: new Date().toISOString() }
            : task
        )
      );
    } catch (error) {
      console.error('Failed to update task:', error);
      // Revert optimistic update on error
      await fetchProject();
    }
  };

  const handleTaskCreate = async (newTaskData: Omit<Task, 'id' | 'createdAt' | 'updatedAt'>) => {
    try {
      // Send task to backend
      const createdTask = await api.createTask(project!.id, {
        title: newTaskData.title,
        description: newTaskData.description || '',
        status: newTaskData.status,
        priority: newTaskData.priority,
        due_date: newTaskData.dueDate,
        phase_id: newTaskData.phaseId,
        subphase_id: newTaskData.subPhaseId,
        assigned_to_id: newTaskData.assignedTo?.id
      });

      // Add the new task to the appropriate subphase
      const normalizedCreatedTask = {
        ...createdTask,
        subphase_id: createdTask.subphase_id || null
      };
      
      // Update the tasks state
      setTasks(prevTasks => [...prevTasks, normalizedCreatedTask]);
      
    } catch (error) {
      console.error('Failed to create task:', error);
      // You might want to show a toast notification here
    }
  };

  const handleTaskDelete = async (taskId: string) => {
    try {
      // Send delete request to backend
      await api.deleteTask(project!.id, taskId);
      
      // Update local state
      setTasks(prevTasks => prevTasks.filter(task => task.id !== taskId));
    } catch (error) {
      console.error('Failed to delete task:', error);
      // Refresh project data on error
      await fetchProject();
    }
  };

  const handleSettingsClick = () => {
    setIsSettingsOpen(true);
  };

  const handleProjectDelete = () => {
    // Navigate back to dashboard after project deletion
    navigate('/dashboard');
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'completed': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'pending': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const getRoleDisplayName = (projectRole: string): string => {
    if (!projectRole) return 'Team Member'; 
    
    const roleMap: { [key: string]: string } = {
      'owner': 'Owner',
      'team_lead': 'Team Lead',
      'team-lead': 'Team Lead',
      'teamlead': 'Team Lead',
      'project_manager': 'Project Manager',
      'project-manager': 'Project Manager',
      'projectmanager': 'Project Manager',
      'member': 'Team Member',
      'developer': 'Developer',
      'designer': 'Designer',
      'analyst': 'Analyst'
    };
    
    const normalizedRole = projectRole.toLowerCase().replace(/\s+/g, '');
    return roleMap[normalizedRole] || projectRole.charAt(0).toUpperCase() + projectRole.slice(1);
  };

  const getRoleBadgeColor = (projectRole: string): string => {
    if (!projectRole) return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    
    const normalizedRole = projectRole.toLowerCase().replace(/\s+/g, '');
    
    switch (normalizedRole) {
      case 'owner':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'team_lead':
      case 'team-lead':
      case 'teamlead':
        return 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200';
      case 'project_manager':
      case 'project-manager':
      case 'projectmanager':
        return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'member':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'developer':
        return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'designer':
        return 'bg-pink-100 text-pink-800 dark:bg-pink-900 dark:text-pink-200';
      case 'analyst':
        return 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200';
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const completedTasks = tasks.filter(task => task.status === 'done').length;
  const totalTasks = tasks.length;
  const progress = totalTasks > 0 ? (completedTasks / totalTasks) * 100 : 0;

  // Check if user can access AI Assistant (lead role required)
  const userCanAccessAI = canAccessAI(roleInfo);

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20">
      {/* Header */}
      <div className="bg-background/50 backdrop-blur border-b border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex justify-between items-start">
            <div className="flex-1">
              <div className="flex items-center space-x-4 mb-4">
                <h1 className="text-3xl font-bold text-foreground">{project.name}</h1>
                <Badge className={getStatusColor(project.status)}>
                  {project.status.charAt(0).toUpperCase() + project.status.slice(1)}
                </Badge>
              </div>
              <p className="text-muted-foreground mb-4 max-w-2xl">{project.description}</p>
              
              <div className="flex items-center space-x-6 text-sm text-muted-foreground">
                <div className="flex items-center">
                  <Calendar className="w-4 h-4 mr-2" />
                  Updated {new Date(project.updatedAt).toLocaleDateString()}
                </div>
                {project.isTeamProject && (
                  <div className="flex items-center">
                    <Users className="w-4 h-4 mr-2" />
                    Team Project
                  </div>
                )}
                <div className="flex items-center">
                  <BarChart3 className="w-4 h-4 mr-2" />
                  {Math.round(progress)}% Complete
                </div>
              </div>
            </div>
            
            <div className="flex flex-col items-end space-y-2">
              <div className="flex items-center space-x-3">
                <Button variant="outline" onClick={handleSettingsClick}>
                  <Settings className="w-4 h-4 mr-2" />
                  Settings
                </Button>

                {shouldShowGatedContent(roleInfo) && userCanAccessAI ? (
                  <Button 
                    onClick={() => setIsAIAssistantOpen(true)}
                    className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                  >
                    <Brain className="w-4 h-4 mr-2" />
                    AI Assistant
                  </Button>
                ) : shouldShowGatedContent(roleInfo) && !userCanAccessAI ? (
                  <div className="flex items-center space-x-2 text-sm text-muted-foreground">
                    <Lock className="w-4 h-4" />
                    <span>AI Assistant requires lead role</span>
                  </div>
                ) : null}
              </div>

              {shouldShowGatedContent(roleInfo) && !userCanAccessAI && (
                <p className="text-xs text-muted-foreground italic">
                  {getPermissionMessage(roleInfo, 'ai')}
                </p>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Tabs value={activeTab} onValueChange={(value) => {
          setActiveTab(value);
          // Save the active tab to localStorage for persistence
          localStorage.setItem(`project-${id}-active-tab`, value);
        }} className="space-y-6">
          <TabsList className="grid w-full grid-cols-7">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="tasks">Tasks</TabsTrigger>
            <TabsTrigger value="time-tracking">Time Tracking</TabsTrigger>
            <TabsTrigger value="smart-management">Smart Management</TabsTrigger>
            <TabsTrigger value="team">Team</TabsTrigger>
            <TabsTrigger value="chat">Chat</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-6">
            {/* Progress Overview */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card className="border-0 bg-background/50 backdrop-blur">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium text-muted-foreground">Overall Progress</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-2xl font-bold">{Math.round(progress)}%</span>
                      <Badge variant="secondary">{completedTasks}/{totalTasks} tasks</Badge>
                    </div>
                    <Progress value={progress} className="h-2" />
                  </div>
                </CardContent>
              </Card>

              <Card className="border-0 bg-background/50 backdrop-blur">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium text-muted-foreground">Active Phase</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    <h3 className="font-semibold">{phases.find(p => p.status === 'active')?.name || 'No active phase'}</h3>
                    <p className="text-sm text-muted-foreground">
                      {phases.find(p => p.status === 'active')?.description || 'All phases completed or none started'}
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Card className="border-0 bg-background/50 backdrop-blur">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium text-muted-foreground">Team Members</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {teamMembers.length > 0 ? (
                      teamMembers.slice(0, 3).map((member) => (
                        <div key={member.user_id} className="flex items-center space-x-3">
                          <Avatar className="w-8 h-8">
                            <AvatarImage src={member.user.avatar} />
                            <AvatarFallback>{member.user.name?.charAt(0)}</AvatarFallback>
                          </Avatar>
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium truncate">{member.user.name}</p>
                            <p className="text-xs text-muted-foreground">
                              {getRoleDisplayName(member.role)}
                            </p>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="text-xs text-muted-foreground">No team members</div>
                    )}
                    {teamMembers.length > 3 && (
                      <p className="text-xs text-muted-foreground">
                        +{teamMembers.length - 3} more members
                      </p>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Phases */}
            <Card className="border-0 bg-background/50 backdrop-blur">
              <CardHeader>
                <CardTitle>Project Phases</CardTitle>
                <CardDescription>Track progress across all project phases</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {phases.length === 0 ? (
                    <div className="text-center py-8 text-muted-foreground">
                      <p>No phases defined for this project yet.</p>
                    </div>
                  ) : (
                    phases.map((phase) => {
                      const subPhasesRaw = phase.subPhases ?? [];


                      // 1. Compute subPhase statuses from their tasks
                      const subPhasesWithTasks = subPhasesRaw.map((subPhase) => {

                        
                        const subPhaseTasks = tasks.filter(
                          (task) => {
                            // Handle both camelCase and snake_case field names
                            const taskSubPhaseId = task.subphaseId || task.subPhaseId || task.subphase_id;
                            const isMatch = String(taskSubPhaseId) === String(subPhase.id);
                            return isMatch;
                          }
                        );

                        const isCompleted =
                          subPhaseTasks.length > 0
                            ? subPhaseTasks.every((task) => task.status === "done")
                            : subPhase.status === "completed";

                        return {
                          ...subPhase,
                          status: isCompleted ? "completed" : "active",
                          tasks: subPhaseTasks,
                        };
                      });

                      // 2. Compute phase status from subPhase statuses
                      const allSubPhasesCompleted =
                        subPhasesWithTasks.length > 0 && subPhasesWithTasks.every(sp => sp.status === 'completed');
                      const phaseStatus = allSubPhasesCompleted ? 'completed' : phase.status;
                      
                      return (
                        <div key={phase.id} className="flex items-start space-x-4 p-4 rounded-lg border border-border bg-background/50">
                          <div className="flex-1">
                            <div className="flex items-center justify-between">
                              <h4 className="font-medium">{phase.name}</h4>
                              <Badge className={getStatusColor(phaseStatus)}>
                                {phaseStatus.charAt(0).toUpperCase() + phaseStatus.slice(1)}
                              </Badge>
                            </div>
                            <p className="text-sm text-muted-foreground mt-1">{phase.description}</p>
                            {phase.startDate && phase.endDate && (
                              <p className="text-xs text-muted-foreground mt-2">
                                {new Date(phase.startDate).toLocaleDateString()} - {new Date(phase.endDate).toLocaleDateString()}
                              </p>
                            )}
                            {subPhasesWithTasks.length > 0 && (
                              <div className="mt-3 space-y-2">
                                <p className="text-xs font-medium text-muted-foreground">Sub-phases:</p>
                                {subPhasesWithTasks.map((subPhase) => (
                                  <div key={subPhase.id} className="ml-4 p-2 bg-muted/30 rounded text-xs">
                                    <div className="flex items-center">
                                      <span className={`font-medium ${subPhase.status === 'completed' ? 'line-through text-green-600' : ''}`}>
                                        {subPhase.name}
                                      </span>
                                      <span className="ml-2 text-muted-foreground">{subPhase.description}</span>
                                      <Badge className={`ml-2 ${getStatusColor(subPhase.status)}`}>
                                        {subPhase.status.charAt(0).toUpperCase() + subPhase.status.slice(1)}
                                      </Badge>
                                    </div>
                                    <div className="flex items-center mb-1">
                                      <input
                                        type="checkbox"
                                        className="mr-2"
                                        checked={subPhase.tasks.length > 0 && subPhase.tasks.every(t => t.status === 'done')}
                                        disabled={subPhase.tasks.length === 0}
                                        onChange={e => {
                                          const newStatus = e.target.checked ? 'done' : 'todo';
                                          setTasks(prev =>
                                            prev.map(task => {
                                              // Handle both camelCase and snake_case field names
                                              const taskSubPhaseId = task.subphaseId || task.subPhaseId || task.subphase_id;
                                              return taskSubPhaseId === subPhase.id ? { ...task, status: newStatus } : task;
                                            })
                                          );
                                        }}
                                      />
                                      <span>
                                        {subPhase.tasks.length === 0 ? (
                                          <span className="text-muted-foreground">No tasks assigned</span>
                                        ) : (
                                          <span>
                                            {subPhase.tasks.map((task, idx) => (
                                              <span key={task.id} className={task.status === 'done' ? 'line-through text-green-500 mr-2' : 'mr-2'}>
                                                {task.title}{idx !== subPhase.tasks.length - 1 && ','}
                                              </span>
                                            ))}
                                          </span>
                                        )}
                                      </span>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="tasks">
            <TaskBoard 
              tasks={tasks} 
              phases={phases} 
              projectId={project.id}
              onTaskUpdate={handleTaskUpdate}
              onTaskCreate={handleTaskCreate}
              onTaskDelete={handleTaskDelete}
            />
          </TabsContent>

          <TabsContent value="team">
            <Card className="border-0 bg-background/50 backdrop-blur">
              <CardHeader>
                <CardTitle>Team Members</CardTitle>
                <CardDescription>Manage project team and permissions</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {teamMembers.length > 0 ? (
                    teamMembers.map((member) => {
                      const roleDisplay = getRoleDisplayName(member.role);
                      const badgeColor = getRoleBadgeColor(member.role);

                      return (
                        <div
                          key={member.user_id}
                          className="flex items-center justify-between p-4 rounded-lg border border-border bg-background/50 hover:bg-background/70 transition-colors"
                        >
                          <div className="flex items-center space-x-3">
                            <Avatar className="w-10 h-10">
                              <AvatarImage src={member.user.avatar} alt={member.user.name} />
                              <AvatarFallback className="font-medium">
                                {member.user.name?.charAt(0) || '?'}
                              </AvatarFallback>
                            </Avatar>
                            <div>
                              <p className="font-medium text-foreground">{member.user.name}</p>
                              <p className="text-sm text-muted-foreground">{member.user.email}</p>
                            </div>
                          </div>
                          <div className="flex items-center space-x-2">
                            <Badge className={badgeColor}>
                              {roleDisplay}
                            </Badge>
                            {/* Optional: Show if this is the current user */}
                            {member.user_id === user?.id && (
                              <Badge variant="outline" className="text-xs">
                                You
                              </Badge>
                            )}
                          </div>
                        </div>
                      );
                    })
                  ) : (
                    <div className="text-center py-8 text-muted-foreground">
                      <Users className="w-16 h-16 mx-auto mb-4 opacity-50" />
                      <p className="text-lg font-medium mb-2">No team members</p>
                      <p className="text-sm">Team members will appear here when they're added to the project.</p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="chat">
            <TeamChat 
              projectId={project.id} 
              fetchProject={fetchProject} 
              roleInfo={roleInfo}
            />
          </TabsContent>

          <TabsContent value="time-tracking">
                            <TimeTracking projectId={project.id} tasks={tasks} teamMembers={project.team} />
          </TabsContent>

          <TabsContent value="smart-management">
            <SmartTaskManagement projectId={project.id} />
          </TabsContent>

          <TabsContent value="analytics">
            <Analytics projectId={project.id} />
          </TabsContent>
        </Tabs>
      </div>

      {shouldShowGatedContent(roleInfo) && userCanAccessAI && (
        <AIAssistant 
          open={isAIAssistantOpen} 
          onOpenChange={setIsAIAssistantOpen}
          projectId={project.id}
          roleInfo={roleInfo}
        />
      )}

      <ProjectSettings
        open={isSettingsOpen}
        onOpenChange={setIsSettingsOpen}
        project={project}
        onProjectUpdate={(updates) => {
          // Handle project updates here
          // Update project state
          setProject(prevProject => ({
            ...prevProject,
            ...updates
          }));
          
        }}
        onProjectDelete={handleProjectDelete}
      />
    </div>
  );
};

export default ProjectDetail;