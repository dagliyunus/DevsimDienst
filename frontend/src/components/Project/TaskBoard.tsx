
import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Task, Phase } from '@/types';
import { Calendar, User, Flag, Plus, Trash2 } from 'lucide-react';
import AddTaskModal from './AddTaskModal';

interface TaskBoardProps {
  tasks: Task[];
  phases: Phase[];
  projectId: string;
  onTaskUpdate: (taskId: string, updates: Partial<Task>) => void;
  onTaskCreate: (task: Omit<Task, 'id' | 'createdAt' | 'updatedAt'>) => void;
  onTaskDelete?: (taskId: string) => void;
}

const TaskBoard: React.FC<TaskBoardProps> = ({ 
  tasks, 
  phases, 
  projectId,
  onTaskUpdate, 
  onTaskCreate, 
  onTaskDelete 
}) => {
  const [selectedPhase, setSelectedPhase] = useState<string>('all');
  const [isAddTaskModalOpen, setIsAddTaskModalOpen] = useState(false);

  const filteredTasks = selectedPhase === 'all' 
    ? tasks 
    : tasks.filter(task => task.phaseId === selectedPhase);

  const tasksByStatus = {
    todo: filteredTasks.filter(task => task.status === 'todo'),
    in_progress: filteredTasks.filter(task => task.status === 'in_progress'),
    review: filteredTasks.filter(task => task.status === 'review'),
    done: filteredTasks.filter(task => task.status === 'done')
  };

  const getPriorityColor = (priority: Task['priority']) => {
    switch (priority) {
      case 'urgent': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'high': return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'medium': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'low': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const handleTaskStatusChange = (taskId: string, newStatus: Task['status']) => {
    onTaskUpdate(taskId, { status: newStatus });
  };

  const handleTaskDelete = (taskId: string) => {
    if (onTaskDelete && window.confirm('Are you sure you want to delete this task?')) {
      onTaskDelete(taskId);
    }
  };

  const columns = [
    { id: 'todo' as const, title: 'To Do', tasks: tasksByStatus.todo },
    { id: 'in_progress' as const, title: 'In Progress', tasks: tasksByStatus.in_progress },
    { id: 'review' as const, title: 'Review', tasks: tasksByStatus.review },
    { id: 'done' as const, title: 'Done', tasks: tasksByStatus.done }
  ];

  const handleTaskDrop = (taskId: string, newStatus: Task['status']) => {
    handleTaskStatusChange(taskId, newStatus);
  };

  const handleTaskCreateSuccess = (newTaskData: Omit<Task, 'id' | 'createdAt' | 'updatedAt'>) => {
    onTaskCreate(newTaskData);
    setIsAddTaskModalOpen(false);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold">Task Board</h2>
          <p className="text-muted-foreground">Manage and track task progress</p>
        </div>
        <div className="flex items-center space-x-4">
          <Select value={selectedPhase} onValueChange={setSelectedPhase}>
            <SelectTrigger className="w-48">
              <SelectValue placeholder="Filter by phase" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Phases</SelectItem>
              {phases.map((phase) => (
                <SelectItem key={phase.id} value={phase.id}>
                  {phase.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button 
            onClick={() => setIsAddTaskModalOpen(true)}
            className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Task
          </Button>
        </div>
      </div>

      {/* Task Board */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {columns.map((column) => (
          <Card 
            key={column.id} 
            className="border-0 bg-background/50 backdrop-blur"
            onDrop={(e) => {
              e.preventDefault();
              const taskId = e.dataTransfer.getData('text/plain');
              handleTaskDrop(taskId, column.id);
            }}
            onDragOver={(e) => e.preventDefault()}
          >
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm font-medium">{column.title}</CardTitle>
                <Badge variant="secondary" className="text-xs">
                  {column.tasks.length}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {column.tasks.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  <p className="text-sm">No tasks</p>
                </div>
              ) : (
                column.tasks.map((task) => (
                  <Card 
                    key={task.id} 
                    className="border border-border hover:shadow-md transition-shadow cursor-pointer group"
                    draggable
                    onDragStart={(e) => {
                      e.dataTransfer.setData('text/plain', task.id);
                    }}
                  >
                    <CardContent className="p-4">
                      <div className="space-y-3">
                        <div className="flex items-start justify-between">
                          <h4 className="font-medium text-sm leading-5 flex-1 pr-2">{task.title}</h4>
                          <div className="flex items-center space-x-1">
                            <Badge className={getPriorityColor(task.priority)}>
                              <Flag className="w-3 h-3 mr-1" />
                              {task.priority}
                            </Badge>
                            {onTaskDelete && (
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-6 w-6 p-0 opacity-0 group-hover:opacity-100 transition-opacity"
                                onClick={() => handleTaskDelete(task.id)}
                              >
                                <Trash2 className="w-3 h-3 text-red-500" />
                              </Button>
                            )}
                          </div>
                        </div>
                        
                        <p className="text-xs text-muted-foreground line-clamp-2">
                          {task.description}
                        </p>
                        
                        <div className="flex items-center justify-between text-xs text-muted-foreground">
                          {task.dueDate && (
                            <div className="flex items-center">
                              <Calendar className="w-3 h-3 mr-1" />
                              {new Date(task.dueDate).toLocaleDateString()}
                            </div>
                          )}
                          
                          {task.assignedTo && (
                            <div className="flex items-center">
                              <Avatar className="w-5 h-5 mr-1">
                                <AvatarImage src={task.assignedTo.avatar} />
                                <AvatarFallback className="text-xs">
                                  {task.assignedTo.name.charAt(0)}
                                </AvatarFallback>
                              </Avatar>
                            </div>
                          )}
                        </div>

                        {/* Task Status Selector */}
                        <div className="pt-2">
                          <Select 
                            value={task.status} 
                            onValueChange={(value) => handleTaskStatusChange(task.id, value as Task['status'])}
                          >
                            <SelectTrigger className="h-6 text-xs">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="todo">To Do</SelectItem>
                              <SelectItem value="in_progress">In Progress</SelectItem>
                              <SelectItem value="review">Review</SelectItem>
                              <SelectItem value="done">Done</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <AddTaskModal
        open={isAddTaskModalOpen}
        onOpenChange={setIsAddTaskModalOpen}
        phases={phases}
        projectId={projectId}
        onTaskCreate={handleTaskCreateSuccess}
      />
    </div>
  );
};

export default TaskBoard;
