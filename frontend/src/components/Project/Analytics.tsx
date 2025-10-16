import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { 
  BarChart3, 
  Clock, 
  Users, 
  Target, 
  TrendingUp, 
  AlertTriangle,
  CheckCircle,
  Play,
  Calendar,
  DollarSign,
  Activity,
  Zap
} from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import { ProjectAnalytics } from '@/types';

interface AnalyticsProps {
  projectId: string;
}

const Analytics: React.FC<AnalyticsProps> = ({ projectId }) => {
  const [analytics, setAnalytics] = useState<ProjectAnalytics | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    fetchAnalytics();
  }, [projectId]);

  const fetchAnalytics = async () => {
    try {
      setIsLoading(true);
      // Add cache-busting parameter
      const data = await api.getProjectAnalytics(projectId);

      setAnalytics(data);
    } catch (error) {
      console.error('Error fetching analytics:', error);
      toast({
        title: 'Error',
        description: 'Failed to load project analytics',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const formatDuration = (minutes: number) => {
    if (!minutes || isNaN(minutes)) return '0h 0m';
    
    // For very small durations (less than 1 minute), show seconds
    if (minutes < 1) {
      const seconds = Math.round(minutes * 60);
      return `${seconds}s`;
    }
    
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    
    if (hours > 0) {
      return `${hours}h ${mins}m`;
    } else {
      return `${mins}m`;
    }
  };

  const getRiskColor = (score: number) => {
    if (score < 20) return 'text-green-600 bg-green-100 dark:bg-green-900 dark:text-green-200';
    if (score < 50) return 'text-yellow-600 bg-yellow-100 dark:bg-yellow-900 dark:text-yellow-200';
    return 'text-red-600 bg-red-100 dark:bg-red-900 dark:text-red-200';
  };

  const getRiskLevel = (score: number) => {
    if (score < 20) return 'Low Risk';
    if (score < 50) return 'Medium Risk';
    return 'High Risk';
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="text-center py-12">
          <BarChart3 className="w-16 h-16 text-muted-foreground mx-auto mb-4 animate-pulse" />
          <p className="text-muted-foreground">Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="space-y-6">
        <div className="text-center py-12">
          <BarChart3 className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">No Analytics Available</h3>
          <p className="text-muted-foreground">
            Start working on your project to see detailed analytics and insights.
          </p>
        </div>
      </div>
    );
  }

  

  return (
    <div className="space-y-6">
      {/* Project Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card key="total-tasks">
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <Target className="w-5 h-5 text-blue-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Total Tasks</p>
                <p className="text-2xl font-bold">{analytics.totalTasks || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card key="completed-tasks">
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <CheckCircle className="w-5 h-5 text-green-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Completed</p>
                <p className="text-2xl font-bold">{analytics.completedTasks || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card key="time-logged">
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <Clock className="w-5 h-5 text-orange-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Time Logged</p>
                <p className="text-2xl font-bold">{formatDuration(analytics.totalTimeLogged)}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card key="team-members">
          <CardContent className="p-4">
            <div className="flex items-center space-x-2">
              <Users className="w-5 h-5 text-purple-600" />
              <div>
                <p className="text-sm font-medium text-muted-foreground">Team Members</p>
                <p className="text-2xl font-bold">{analytics.activeTeamMembers || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Progress Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <TrendingUp className="w-5 h-5" />
              <span>Overall Progress</span>
            </CardTitle>
            <CardDescription>
              Project completion and task status breakdown
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-medium">Completion Rate</span>
                <span className="text-sm font-bold">{(analytics.completionRate || 0).toFixed(1)}%</span>
              </div>
              <Progress value={analytics.completionRate || 0} className="h-3" />
            </div>

            <div className="grid grid-cols-3 gap-4 text-center">
              <div key="pending-tasks">
                <p className="text-2xl font-bold text-blue-600">{analytics.pendingTasks || 0}</p>
                <p className="text-xs text-muted-foreground">To Do</p>
              </div>
              <div key="in-progress-tasks">
                <p className="text-2xl font-bold text-orange-600">{analytics.inProgressTasks || 0}</p>
                <p className="text-xs text-muted-foreground">In Progress</p>
              </div>
              <div key="completed-tasks-overview">
                <p className="text-2xl font-bold text-green-600">{analytics.completedTasks || 0}</p>
                <p className="text-xs text-muted-foreground">Completed</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Activity className="w-5 h-5" />
              <span>Risk Assessment</span>
            </CardTitle>
            <CardDescription>
              Project health and risk indicators
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Risk Score</span>
              <Badge className={getRiskColor(analytics.riskScore)}>
                {getRiskLevel(analytics.riskScore)}
              </Badge>
            </div>

            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm">Overdue Tasks</span>
                <div className="flex items-center space-x-2">
                  <span className="text-sm font-medium">{analytics.overdueTasks}</span>
                  {analytics.overdueTasks > 0 && (
                    <AlertTriangle className="w-4 h-4 text-red-500" />
                  )}
                </div>
              </div>

              <div className="flex justify-between items-center">
                <span className="text-sm">High Priority Tasks</span>
                <span className="text-sm font-medium">{analytics.highPriorityTasks}</span>
              </div>

              <div className="flex justify-between items-center">
                <span className="text-sm">Team Productivity</span>
                <span className="text-sm font-medium">{(analytics.teamProductivity || 0).toFixed(1)}%</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Phase Progress */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Calendar className="w-5 h-5" />
            <span>Phase Progress</span>
          </CardTitle>
          <CardDescription>
            Progress breakdown by project phases
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {(analytics.phaseProgress || []).map((phase) => (
              <div key={phase.phaseId} className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="font-medium">{phase.phaseName}</span>
                  <span className="text-sm text-muted-foreground">
                    {phase.completedTasks}/{phase.totalTasks} tasks
                  </span>
                </div>
                <div className="flex items-center space-x-2">
                  <Progress value={phase.progressRate || 0} className="flex-1 h-2" />
                  <span className="text-sm font-medium w-12 text-right">
                    {(phase.progressRate || 0).toFixed(0)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Team Performance */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Users className="w-5 h-5" />
            <span>Team Performance</span>
          </CardTitle>
          <CardDescription>
            Individual team member contributions and productivity
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {(analytics.memberContributions || []).map((member) => (
              <div key={member.userId} className="flex items-center justify-between p-3 border rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center space-x-2">
                    <span className="font-medium">{member.userName}</span>
                    <Badge variant="outline" className="text-xs">
                      {member.tasksCompleted}/{member.tasksAssigned} tasks
                    </Badge>
                  </div>
                  <div className="flex items-center space-x-4 mt-1">
                    <span className="text-xs text-muted-foreground">
                      Time: {formatDuration(member.timeLoggedMinutes)}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      Completion: {(member.contributionRate || 0).toFixed(1)}%
                    </span>
                  </div>
                </div>
                <div className="flex items-center space-x-2">
                  <Progress value={member.contributionRate || 0} className="w-20 h-2" />
                  <span className="text-sm font-medium w-12 text-right">
                    {(member.contributionRate || 0).toFixed(0)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Weekly Velocity */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Zap className="w-5 h-5" />
            <span>Weekly Velocity</span>
          </CardTitle>
          <CardDescription>
            Task completion velocity over the last 4 weeks
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {(analytics.weeklyVelocity || []).map((week, index) => (
              <div key={index} className="text-center p-3 border rounded-lg">
                <p className="text-sm font-medium text-muted-foreground">Week {index + 1}</p>
                <p className="text-2xl font-bold text-blue-600">{week.tasksCompleted || 0}</p>
                <p className="text-xs text-muted-foreground">tasks completed</p>
                <p className="text-xs text-muted-foreground mt-1">
                  {formatDuration(week.timeLogged)} logged
                </p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Time Analytics */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Clock className="w-5 h-5" />
            <span>Time Analytics</span>
          </CardTitle>
          <CardDescription>
            Time tracking insights and productivity metrics
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="text-center p-4 border rounded-lg">
              <p className="text-sm font-medium text-muted-foreground">Total Time Logged</p>
              <p className="text-2xl font-bold text-blue-600">
                {formatDuration(analytics.totalTimeLogged)}
              </p>
              <p className="text-xs text-muted-foreground">
                {(analytics.totalTimeLoggedHours || 0).toFixed(1)} hours
              </p>
            </div>

            <div className="text-center p-4 border rounded-lg">
              <p className="text-sm font-medium text-muted-foreground">Average Task Duration</p>
              <p className="text-2xl font-bold text-green-600">
                {formatDuration(analytics.averageTaskDuration)}
              </p>
              <p className="text-xs text-muted-foreground">per task</p>
            </div>

            <div className="text-center p-4 border rounded-lg">
              <p className="text-sm font-medium text-muted-foreground">Time Estimation Accuracy</p>
              <p className="text-2xl font-bold text-purple-600">
                {(analytics.estimatedVsActualTime || 0).toFixed(1)}%
              </p>
              <p className="text-xs text-muted-foreground">accuracy</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Refresh Button */}
      <div className="flex justify-center">
        <Button onClick={fetchAnalytics} variant="outline">
          <BarChart3 className="w-4 h-4 mr-2" />
          Refresh Analytics
        </Button>
      </div>
    </div>
  );
};

export default Analytics;
