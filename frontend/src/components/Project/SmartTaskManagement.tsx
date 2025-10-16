import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { 
  Brain, 
  Target, 
  Clock, 
  Users, 
  TrendingUp, 
  Zap,
  ArrowUp,
  ArrowDown,
  Minus,
  Calendar,
  AlertTriangle,
  CheckCircle,
  Play
} from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import { SmartPrioritizationResult, AutoSchedulingResult } from '@/types';

interface SmartTaskManagementProps {
  projectId: string;
}

const SmartTaskManagement: React.FC<SmartTaskManagementProps> = ({ projectId }) => {
  const [prioritizationResult, setPrioritizationResult] = useState<SmartPrioritizationResult | null>(null);
  const [schedulingResult, setSchedulingResult] = useState<AutoSchedulingResult | null>(null);
  const [isLoadingPrioritization, setIsLoadingPrioritization] = useState(false);
  const [isLoadingScheduling, setIsLoadingScheduling] = useState(false);

  const runSmartPrioritization = async () => {
    try {
      setIsLoadingPrioritization(true);
      const result = await api.getSmartPrioritization(projectId);
      setPrioritizationResult(result);
      toast({
        title: 'Smart Prioritization Complete',
        description: `Analyzed ${result.total_tasks} tasks and provided optimization suggestions`,
      });
    } catch (error) {
      console.error('Error running smart prioritization:', error);
      toast({
        title: 'Error',
        description: 'Failed to run smart prioritization',
        variant: 'destructive',
      });
    } finally {
      setIsLoadingPrioritization(false);
    }
  };

  const runAutoScheduling = async () => {
    try {
      setIsLoadingScheduling(true);
      const result = await api.getAutoScheduling(projectId);
      setSchedulingResult(result);
      toast({
        title: 'Auto Scheduling Complete',
        description: `Scheduled ${result.total_tasks_scheduled} tasks based on team capacity`,
      });
    } catch (error) {
      console.error('Error running auto scheduling:', error);
      toast({
        title: 'Error',
        description: 'Failed to run auto scheduling',
        variant: 'destructive',
      });
    } finally {
      setIsLoadingScheduling(false);
    }
  };

  const getPriorityIcon = (currentPriority: string, suggestedPriority: string) => {
    if (currentPriority === suggestedPriority) return <Minus className="w-4 h-4 text-gray-500" />;
    if (suggestedPriority === 'high' || suggestedPriority === 'urgent') return <ArrowUp className="w-4 h-4 text-red-500" />;
    return <ArrowDown className="w-4 h-4 text-green-500" />;
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'urgent': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'high': return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'medium': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'low': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-red-600';
    if (score >= 60) return 'text-orange-600';
    return 'text-green-600';
  };

  return (
    <div className="space-y-6">
      {/* Smart Management Overview */}
      <Card className="border-blue-200 bg-blue-50 dark:bg-blue-950/20 dark:border-blue-800">
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Brain className="w-5 h-5 text-blue-600" />
            <span>AI-Powered Task Management</span>
          </CardTitle>
          <CardDescription>
            Use AI to optimize task prioritization and scheduling for better project outcomes
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <h4 className="font-medium flex items-center space-x-2">
                <Target className="w-4 h-4" />
                <span>Smart Prioritization</span>
              </h4>
              <p className="text-sm text-muted-foreground">
                AI analyzes task dependencies, deadlines, and team capacity to suggest optimal task ordering
              </p>
              <Button 
                onClick={runSmartPrioritization} 
                disabled={isLoadingPrioritization}
                className="w-full"
              >
                {isLoadingPrioritization ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Brain className="w-4 h-4 mr-2" />
                    Run Smart Prioritization
                  </>
                )}
              </Button>
            </div>

            <div className="space-y-2">
              <h4 className="font-medium flex items-center space-x-2">
                <Calendar className="w-4 h-4" />
                <span>Auto Scheduling</span>
              </h4>
              <p className="text-sm text-muted-foreground">
                Automatically assign tasks based on team workload and individual capacity
              </p>
              <Button 
                onClick={runAutoScheduling} 
                disabled={isLoadingScheduling}
                variant="outline"
                className="w-full"
              >
                {isLoadingScheduling ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-current mr-2"></div>
                    Scheduling...
                  </>
                ) : (
                  <>
                    <Users className="w-4 h-4 mr-2" />
                    Run Auto Scheduling
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Smart Prioritization Results */}
      {prioritizationResult && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <TrendingUp className="w-5 h-5" />
              <span>Smart Prioritization Results</span>
            </CardTitle>
            <CardDescription>
              AI-suggested task prioritization based on dependencies, deadlines, and team capacity
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <div className="flex items-center space-x-2">
                  <Brain className="w-4 h-4 text-blue-600" />
                  <span className="font-medium">Analysis Summary</span>
                </div>
                <div className="text-sm text-muted-foreground">
                  {prioritizationResult.total_tasks} tasks analyzed on {prioritizationResult.prioritization_date}
                </div>
              </div>

              <div className="space-y-3">
                {prioritizationResult.prioritized_tasks?.map((task, index) => (
                  <div key={task.task_id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2 mb-2">
                        <span className="font-medium">{task.task_title}</span>
                        {getPriorityIcon(task.current_priority, task.suggested_priority)}
                      </div>
                      <p className="text-sm text-muted-foreground">{task.reasoning}</p>
                    </div>
                    
                    <div className="flex items-center space-x-3">
                      <div className="text-right">
                        <div className="flex items-center space-x-2">
                          <Badge className={getPriorityColor(task.current_priority)}>
                            {task.current_priority}
                          </Badge>
                          <span className="text-muted-foreground">→</span>
                          <Badge className={getPriorityColor(task.suggested_priority)}>
                            {task.suggested_priority}
                          </Badge>
                        </div>
                        <p className={`text-sm font-medium ${getScoreColor(task.priority_score)}`}>
                          Score: {task.priority_score}
                        </p>
                      </div>
                    </div>
                  </div>
                )) || (
                  <div className="text-center py-8 text-muted-foreground">
                    <Target className="w-8 h-8 mx-auto mb-2 opacity-50" />
                    <p>No prioritization results available</p>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Auto Scheduling Results */}
      {schedulingResult && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Calendar className="w-5 h-5" />
              <span>Auto Scheduling Results</span>
            </CardTitle>
            <CardDescription>
              Task assignments optimized for team capacity and workload distribution
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <div className="flex items-center space-x-2">
                  <Users className="w-4 h-4 text-green-600" />
                  <span className="font-medium">Scheduling Summary</span>
                </div>
                <div className="text-sm text-muted-foreground">
                  {schedulingResult.total_tasks_scheduled} tasks scheduled on {schedulingResult.scheduling_date}
                </div>
              </div>

              <div className="space-y-3">
                {schedulingResult.scheduled_tasks?.map((task) => (
                  <div key={task.task_id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2 mb-2">
                        <span className="font-medium">{task.task_title}</span>
                        <Badge variant="outline" className="text-xs">
                          {task.estimated_hours}h estimated
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">{task.reasoning}</p>
                    </div>
                    
                    <div className="flex items-center space-x-3">
                      <div className="text-right">
                        <div className="flex items-center space-x-2">
                          <Users className="w-4 h-4 text-blue-600" />
                          <span className="font-medium">{task.suggested_assignee_name}</span>
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {task.estimated_hours} hours
                        </p>
                      </div>
                    </div>
                  </div>
                )) || (
                  <div className="text-center py-8 text-muted-foreground">
                    <Calendar className="w-8 h-8 mx-auto mb-2 opacity-50" />
                    <p>No scheduling results available</p>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* AI Insights */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Zap className="w-5 h-5" />
            <span>AI Insights & Recommendations</span>
          </CardTitle>
          <CardDescription>
            Actionable insights to improve project efficiency and team productivity
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-3">
              <h4 className="font-medium flex items-center space-x-2">
                <Target className="w-4 h-4 text-blue-600" />
                <span>Prioritization Tips</span>
              </h4>
              <ul className="space-y-2 text-sm">
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Focus on high-impact, low-effort tasks first</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Consider task dependencies when setting priorities</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Balance urgent tasks with important long-term goals</span>
                </li>
                <li className="flex items-start space-x-2">
                  <AlertTriangle className="w-4 h-4 text-orange-500 mt-0.5 flex-shrink-0" />
                  <span>Review overdue tasks and adjust priorities accordingly</span>
                </li>
              </ul>
            </div>

            <div className="space-y-3">
              <h4 className="font-medium flex items-center space-x-2">
                <Users className="w-4 h-4 text-green-600" />
                <span>Scheduling Best Practices</span>
              </h4>
              <ul className="space-y-2 text-sm">
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Distribute workload evenly across team members</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Consider individual strengths and expertise</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Account for current workload and availability</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span>Plan for buffer time and unexpected delays</span>
                </li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Performance Metrics */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <TrendingUp className="w-5 h-5" />
            <span>Expected Performance Impact</span>
          </CardTitle>
          <CardDescription>
            Projected improvements from implementing AI-suggested optimizations
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="text-center p-4 border rounded-lg">
              <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900 rounded-full flex items-center justify-center mx-auto mb-3">
                <Clock className="w-6 h-6 text-blue-600" />
              </div>
              <h4 className="font-medium mb-1">Time Efficiency</h4>
              <p className="text-2xl font-bold text-blue-600">+25%</p>
              <p className="text-xs text-muted-foreground">Expected improvement</p>
            </div>

            <div className="text-center p-4 border rounded-lg">
              <div className="w-12 h-12 bg-green-100 dark:bg-green-900 rounded-full flex items-center justify-center mx-auto mb-3">
                <Target className="w-6 h-6 text-green-600" />
              </div>
              <h4 className="font-medium mb-1">Task Completion</h4>
              <p className="text-2xl font-bold text-green-600">+15%</p>
              <p className="text-xs text-muted-foreground">Faster delivery</p>
            </div>

            <div className="text-center p-4 border rounded-lg">
              <div className="w-12 h-12 bg-purple-100 dark:bg-purple-900 rounded-full flex items-center justify-center mx-auto mb-3">
                <Users className="w-6 h-6 text-purple-600" />
              </div>
              <h4 className="font-medium mb-1">Team Productivity</h4>
              <p className="text-2xl font-bold text-purple-600">+20%</p>
              <p className="text-xs text-muted-foreground">Better utilization</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default SmartTaskManagement;
