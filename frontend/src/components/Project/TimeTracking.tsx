import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Progress } from '@/components/ui/progress';
import { 
  Clock, 
  Play, 
  Pause, 
  Square, 
  Plus, 
  Edit, 
  Trash2, 
  DollarSign,
  Calendar,
  BarChart3,
  Timer
} from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import { TimeEntry, TimeEntrySummary, Task } from '@/types';
import { useAuth } from '@/contexts/AuthContext';
import { useProjectRole } from '@/lib/utils';

interface TimeTrackingProps {
  projectId: string;
  tasks: Task[];
  teamMembers: any[];
}

interface ActiveTimer {
  taskId: string;
  startTime: Date;
  entryId?: string;
  totalElapsed: number; // Track total elapsed time including pauses
  isPaused: boolean;
  pauseStartTime?: Date;
  sessionStartTime: Date; // Track the current session start time
}

const TimeTracking: React.FC<TimeTrackingProps> = ({ projectId, tasks, teamMembers }) => {
  const { user } = useAuth();
  const { isLead, role } = useProjectRole(teamMembers, user?.id);
  
  const [timeEntries, setTimeEntries] = useState<TimeEntry[]>([]);
  const [timeSummary, setTimeSummary] = useState<TimeEntrySummary | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [activeTimer, setActiveTimer] = useState<ActiveTimer | null>(null);
  const [isAddEntryOpen, setIsAddEntryOpen] = useState(false);
  const [isEditEntryOpen, setIsEditEntryOpen] = useState(false);
  const [selectedEntry, setSelectedEntry] = useState<TimeEntry | null>(null);
  const [elapsedTime, setElapsedTime] = useState(0);

  // Helper function to check if user can modify a time entry
  const canModifyEntry = (entry: TimeEntry): boolean => {
    if (!user) return false;
    // User can modify their own entries
    if (entry.userId === user.id) return true;
    // Leads can modify any entry
    return isLead;
  };

  // Form state for new time entry
  const [newEntry, setNewEntry] = useState({
    taskId: '',
    startTime: '',
    endTime: '',
    description: '',
    isBillable: true,
    hourlyRate: 0
  });

  // Form state for editing time entry
  const [editEntry, setEditEntry] = useState({
    endTime: '',
    description: '',
    isBillable: true,
    hourlyRate: 0
  });

  useEffect(() => {
    fetchTimeData();
  }, [projectId]);

  // Load timer state from localStorage on component mount
  useEffect(() => {
    const savedTimer = localStorage.getItem(`timer_${projectId}`);
    if (savedTimer) {
      try {
        const timerData = JSON.parse(savedTimer);
        // Convert string dates back to Date objects
        timerData.startTime = new Date(timerData.startTime);
        timerData.sessionStartTime = new Date(timerData.sessionStartTime);
        if (timerData.pauseStartTime) {
          timerData.pauseStartTime = new Date(timerData.pauseStartTime);
        }
        setActiveTimer(timerData);
        
        // Calculate elapsed time for display
        if (timerData.isPaused) {
          setElapsedTime(timerData.totalElapsed);
        } else {
          const currentSessionElapsed = Date.now() - timerData.sessionStartTime.getTime();
          setElapsedTime(timerData.totalElapsed + currentSessionElapsed);
        }
      } catch (error) {
        console.error('Error loading timer state:', error);
        localStorage.removeItem(`timer_${projectId}`);
      }
    }
  }, [projectId]);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (activeTimer && !activeTimer.isPaused) {
      interval = setInterval(() => {
        const currentSessionElapsed = Date.now() - activeTimer.sessionStartTime.getTime();
        setElapsedTime(activeTimer.totalElapsed + currentSessionElapsed);
      }, 1000);
    } else if (activeTimer && activeTimer.isPaused) {
      // When paused, show the total elapsed time
      setElapsedTime(activeTimer.totalElapsed);
    }
    return () => clearInterval(interval);
  }, [activeTimer]);

  // Save timer state to localStorage whenever it changes
  useEffect(() => {
    if (activeTimer) {
      localStorage.setItem(`timer_${projectId}`, JSON.stringify(activeTimer));
    } else {
      localStorage.removeItem(`timer_${projectId}`);
    }
  }, [activeTimer, projectId]);

  const fetchTimeData = async () => {
    try {
      setIsLoading(true);
      const [entries, summary] = await Promise.all([
        api.getProjectTimeEntries(projectId),
        api.getProjectTimeSummary(projectId)
      ]);
      
      // Debug logging
      console.log('DEBUG: Received time entries:', entries);
      console.log('DEBUG: Received time summary:', summary);
      
      setTimeEntries(entries);
      setTimeSummary(summary);
    } catch (error) {
      console.error('Error fetching time data:', error);
      toast({
        title: 'Error',
        description: 'Failed to load time tracking data',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const startTimer = async (taskId: string) => {
    try {
      const startTime = new Date();
      const timeEntry = await api.createTimeEntry(projectId, taskId, {
        startTime: startTime.toISOString(),
        isBillable: true
      });
      
      setActiveTimer({
        taskId,
        startTime,
        entryId: timeEntry.id,
        totalElapsed: 0,
        isPaused: false,
        sessionStartTime: startTime
      });
      setElapsedTime(0);
      
      toast({
        title: 'Timer Started',
        description: 'Time tracking has begun',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error starting timer:', error);
      toast({
        title: 'Error',
        description: 'Failed to start timer',
        variant: 'destructive',
      });
    }
  };

  const stopTimer = async () => {
    if (!activeTimer?.entryId) return;
    
    try {
      // Calculate the total time worked
      let totalTimeWorked = activeTimer.totalElapsed;
      
      if (!activeTimer.isPaused) {
        // If not paused, add the current session time
        const currentSessionElapsed = Date.now() - activeTimer.sessionStartTime.getTime();
        totalTimeWorked += currentSessionElapsed;
      }
      
      const endTime = new Date();
      await api.updateTimeEntry(activeTimer.entryId, {
        endTime: endTime.toISOString(),
        durationSeconds: Math.round(totalTimeWorked / 1000) // Convert milliseconds to seconds
      });
      
      setActiveTimer(null);
      setElapsedTime(0);
      localStorage.removeItem(`timer_${projectId}`);
      
      toast({
        title: 'Timer Stopped',
        description: `Time entry saved successfully. Total time: ${Math.round(totalTimeWorked / 1000)} seconds`,
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error stopping timer:', error);
      toast({
        title: 'Error',
        description: 'Failed to stop timer',
        variant: 'destructive',
      });
    }
  };

  const pauseTimer = async () => {
    if (!activeTimer?.entryId) return;
    
    try {
      // Calculate the time worked in this session
      const currentSessionElapsed = Date.now() - activeTimer.sessionStartTime.getTime();
      const newTotalElapsed = activeTimer.totalElapsed + currentSessionElapsed;
      
      // Update the timer state to paused
      setActiveTimer({
        ...activeTimer,
        totalElapsed: newTotalElapsed,
        isPaused: true,
        pauseStartTime: new Date()
      });
      
      // Update the time entry with the current elapsed time
      const endTime = new Date();
      await api.updateTimeEntry(activeTimer.entryId, {
        endTime: endTime.toISOString(),
        durationSeconds: Math.round(newTotalElapsed / 1000) // Convert milliseconds to seconds
      });
      
      setElapsedTime(newTotalElapsed);
      
      toast({
        title: 'Timer Paused',
        description: 'Time entry paused successfully',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error pausing timer:', error);
      toast({
        title: 'Error',
        description: 'Failed to pause timer',
        variant: 'destructive',
      });
    }
  };

  const resumeTimer = async () => {
    if (!activeTimer?.entryId) return;
    
    try {
      // Instead of creating a new time entry, we'll just update the timer state
      // The existing time entry will continue to track the total time
      const startTime = new Date();
      
      // Update the timer state to resumed
      setActiveTimer({
        ...activeTimer,
        sessionStartTime: startTime,
        isPaused: false
      });
      
      toast({
        title: 'Timer Resumed',
        description: 'Time tracking resumed',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error resuming timer:', error);
      toast({
        title: 'Error',
        description: 'Failed to resume timer',
        variant: 'destructive',
      });
    }
  };

  const handleAddEntry = async () => {
    if (!newEntry.taskId || !newEntry.startTime) {
      toast({
        title: 'Validation Error',
        description: 'Please fill in all required fields',
        variant: 'destructive',
      });
      return;
    }

    try {
      await api.createTimeEntry(projectId, newEntry.taskId, {
        startTime: newEntry.startTime,
        endTime: newEntry.endTime || undefined,
        description: newEntry.description,
        isBillable: newEntry.isBillable,
        hourlyRate: newEntry.hourlyRate || undefined
      });

      setNewEntry({
        taskId: '',
        startTime: '',
        endTime: '',
        description: '',
        isBillable: true,
        hourlyRate: 0
      });
      setIsAddEntryOpen(false);
      
      toast({
        title: 'Success',
        description: 'Time entry added successfully',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error adding time entry:', error);
      toast({
        title: 'Error',
        description: 'Failed to add time entry',
        variant: 'destructive',
      });
    }
  };

  const handleEditEntry = async () => {
    if (!selectedEntry) return;

    try {
      await api.updateTimeEntry(selectedEntry.id, {
        endTime: editEntry.endTime || undefined,
        description: editEntry.description,
        isBillable: editEntry.isBillable,
        hourlyRate: editEntry.hourlyRate || undefined
      });

      setIsEditEntryOpen(false);
      setSelectedEntry(null);
      
      toast({
        title: 'Success',
        description: 'Time entry updated successfully',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error updating time entry:', error);
      toast({
        title: 'Error',
        description: 'Failed to update time entry',
        variant: 'destructive',
      });
    }
  };

  const handleDeleteEntry = async (entryId: string) => {
    if (!confirm('Are you sure you want to delete this time entry?')) return;

    try {
      await api.deleteTimeEntry(entryId);
      
      toast({
        title: 'Success',
        description: 'Time entry deleted successfully',
      });
      
      fetchTimeData();
    } catch (error) {
      console.error('Error deleting time entry:', error);
      toast({
        title: 'Error',
        description: 'Failed to delete time entry',
        variant: 'destructive',
      });
    }
  };

  const formatDuration = (minutes: number) => {
    console.log('DEBUG: formatDuration called with minutes:', minutes, 'type:', typeof minutes);
    if (minutes < 1) {
      // For durations less than 1 minute, show seconds
      const seconds = Math.round(minutes * 60);
      console.log('DEBUG: Less than 1 minute, showing seconds:', seconds);
      return `${seconds}s`;
    }
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    if (hours > 0) {
      console.log('DEBUG: Showing hours and minutes:', hours, 'h', mins, 'm');
      return `${hours}h ${mins}m`;
    } else {
      console.log('DEBUG: Showing only minutes:', mins, 'm');
      return `${mins}m`;
    }
  };

  const formatElapsedTime = (milliseconds: number) => {
    const seconds = Math.floor(milliseconds / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    return `${hours.toString().padStart(2, '0')}:${(minutes % 60).toString().padStart(2, '0')}:${(seconds % 60).toString().padStart(2, '0')}`;
  };

  const getTaskName = (taskId: string) => {
    const task = tasks.find(t => t.id === taskId);
    return task?.title || 'Unknown Task';
  };

  const getActiveTaskName = () => {
    if (!activeTimer) return '';
    return getTaskName(activeTimer.taskId);
  };

  return (
    <div className="space-y-6">
      {/* Active Timer */}
      {activeTimer && (
        <Card className="border-green-200 bg-green-50 dark:bg-green-950/20 dark:border-green-800">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Timer className="w-5 h-5 text-green-600" />
              <span>Active Timer</span>
            </CardTitle>
            <CardDescription>
              Currently tracking time for: <strong>{getActiveTaskName()}</strong>
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div className={`text-3xl font-mono font-bold ${activeTimer?.isPaused ? 'text-orange-600' : 'text-green-600'}`}>
                {formatElapsedTime(elapsedTime)}
                {activeTimer?.isPaused && <span className="text-sm ml-2">(PAUSED)</span>}
              </div>
              <div className="flex space-x-2">
                {activeTimer?.isPaused ? (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={resumeTimer}
                    className="border-green-200 text-green-700 hover:bg-green-100"
                  >
                    <Play className="w-4 h-4 mr-1" />
                    Resume
                  </Button>
                ) : (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={pauseTimer}
                    className="border-orange-200 text-orange-700 hover:bg-orange-100"
                  >
                    <Pause className="w-4 h-4 mr-1" />
                    Pause
                  </Button>
                )}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={stopTimer}
                  className="border-red-200 text-red-700 hover:bg-red-100"
                >
                  <Square className="w-4 h-4 mr-1" />
                  Stop
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Time Summary */}
      {timeSummary && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <Clock className="w-5 h-5 text-blue-600" />
                <div>
                  <p className="text-sm font-medium text-muted-foreground">Total Time</p>
                  <p className="text-2xl font-bold">{formatDuration(timeSummary.totalMinutes)}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <DollarSign className="w-5 h-5 text-green-600" />
                <div>
                  <p className="text-sm font-medium text-muted-foreground">Billable Time</p>
                  <p className="text-2xl font-bold">{formatDuration(timeSummary.billableMinutes)}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <BarChart3 className="w-5 h-5 text-purple-600" />
                <div>
                  <p className="text-sm font-medium text-muted-foreground">Sessions</p>
                  <p className="text-2xl font-bold">{timeSummary.totalEntries}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <Calendar className="w-5 h-5 text-orange-600" />
                <div>
                  <p className="text-sm font-medium text-muted-foreground">Avg Session</p>
                  <p className="text-2xl font-bold">{Math.round(timeSummary.averageSessionLength)}m</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Quick Start Timer */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>Quick Start Timer</span>
            <Dialog open={isAddEntryOpen} onOpenChange={setIsAddEntryOpen}>
              <DialogTrigger asChild>
                <Button variant="outline" size="sm">
                  <Plus className="w-4 h-4 mr-1" />
                  Manual Entry
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Add Time Entry</DialogTitle>
                  <DialogDescription>
                    Manually add a time entry for any task
                  </DialogDescription>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="task-select">Task</Label>
                    <Select value={newEntry.taskId} onValueChange={(value) => setNewEntry({...newEntry, taskId: value})}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select a task" />
                      </SelectTrigger>
                      <SelectContent>
                        {tasks.map((task) => (
                          <SelectItem key={task.id} value={task.id}>
                            {task.title}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label htmlFor="start-time">Start Time</Label>
                      <Input
                        id="start-time"
                        type="datetime-local"
                        value={newEntry.startTime}
                        onChange={(e) => setNewEntry({...newEntry, startTime: e.target.value})}
                      />
                    </div>
                    <div>
                      <Label htmlFor="end-time">End Time (Optional)</Label>
                      <Input
                        id="end-time"
                        type="datetime-local"
                        value={newEntry.endTime}
                        onChange={(e) => setNewEntry({...newEntry, endTime: e.target.value})}
                      />
                    </div>
                  </div>
                  
                  <div>
                    <Label htmlFor="description">Description</Label>
                    <Textarea
                      id="description"
                      placeholder="What did you work on?"
                      value={newEntry.description}
                      onChange={(e) => setNewEntry({...newEntry, description: e.target.value})}
                    />
                  </div>
                  
                  <div className="flex items-center space-x-4">
                    <div className="flex items-center space-x-2">
                      <Switch
                        id="billable"
                        checked={newEntry.isBillable}
                        onCheckedChange={(checked) => setNewEntry({...newEntry, isBillable: checked})}
                      />
                      <Label htmlFor="billable">Billable</Label>
                    </div>
                    
                    {newEntry.isBillable && (
                      <div className="flex-1">
                        <Label htmlFor="hourly-rate">Hourly Rate ($)</Label>
                        <Input
                          id="hourly-rate"
                          type="number"
                          step="0.01"
                          value={newEntry.hourlyRate}
                          onChange={(e) => setNewEntry({...newEntry, hourlyRate: parseFloat(e.target.value) || 0})}
                        />
                      </div>
                    )}
                  </div>
                  
                  <div className="flex justify-end space-x-2">
                    <Button variant="outline" onClick={() => setIsAddEntryOpen(false)}>
                      Cancel
                    </Button>
                    <Button onClick={handleAddEntry}>
                      Add Entry
                    </Button>
                  </div>
                </div>
              </DialogContent>
            </Dialog>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {tasks.map((task) => (
              <div key={task.id} className="flex items-center justify-between p-3 border rounded-lg">
                <div className="flex-1">
                  <p className="font-medium text-sm">{task.title}</p>
                  <p className="text-xs text-muted-foreground">{task.status}</p>
                </div>
                <Button
                  size="sm"
                  onClick={() => startTimer(task.id)}
                  disabled={activeTimer?.taskId === task.id}
                  className="ml-2"
                >
                  <Play className="w-4 h-4" />
                </Button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Time Entries List */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Time Entries</CardTitle>
          <CardDescription>
            View and manage your time tracking entries
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-center py-8">
              <p className="text-muted-foreground">Loading time entries...</p>
            </div>
          ) : timeEntries.length === 0 ? (
            <div className="text-center py-8">
              <Clock className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
              <p className="text-muted-foreground">No time entries yet</p>
              <p className="text-sm text-muted-foreground">Start tracking your time to see entries here</p>
            </div>
          ) : (
            <div className="space-y-4">
              {timeEntries.slice(0, 10).map((entry) => (
                <div key={entry.id} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <h4 className="font-medium">{getTaskName(entry.taskId)}</h4>
                      {entry.isBillable && (
                        <Badge variant="secondary" className="text-xs">
                          <DollarSign className="w-3 h-3 mr-1" />
                          Billable
                        </Badge>
                      )}
                    </div>
                    <p className="text-sm text-muted-foreground">
                      {new Date(entry.startTime).toLocaleDateString()} - {new Date(entry.startTime).toLocaleTimeString()}
                      {entry.endTime && ` to ${new Date(entry.endTime).toLocaleTimeString()}`}
                    </p>
                    {entry.description && (
                      <p className="text-sm text-muted-foreground mt-1">{entry.description}</p>
                    )}
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <div className="text-right">
                      <p className="font-medium">{formatDuration(entry.durationMinutes || 0)}</p>
                      {entry.hourlyRate && (
                        <p className="text-xs text-muted-foreground">
                          ${((entry.durationMinutes || 0) / 60 * entry.hourlyRate).toFixed(2)}
                        </p>
                      )}
                    </div>
                    
                    <div className="flex space-x-1">
                      {canModifyEntry(entry) && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setSelectedEntry(entry);
                            setEditEntry({
                              endTime: entry.endTime || '',
                              description: entry.description || '',
                              isBillable: entry.isBillable,
                              hourlyRate: entry.hourlyRate || 0
                            });
                            setIsEditEntryOpen(true);
                          }}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                      )}
                      {isLead && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDeleteEntry(entry.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Edit Time Entry Dialog */}
      <Dialog open={isEditEntryOpen} onOpenChange={setIsEditEntryOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Time Entry</DialogTitle>
            <DialogDescription>
              Update the details of this time entry
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label htmlFor="edit-end-time">End Time</Label>
              <Input
                id="edit-end-time"
                type="datetime-local"
                value={editEntry.endTime}
                onChange={(e) => setEditEntry({...editEntry, endTime: e.target.value})}
              />
            </div>
            
            <div>
              <Label htmlFor="edit-description">Description</Label>
              <Textarea
                id="edit-description"
                placeholder="What did you work on?"
                value={editEntry.description}
                onChange={(e) => setEditEntry({...editEntry, description: e.target.value})}
              />
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <Switch
                  id="edit-billable"
                  checked={editEntry.isBillable}
                  onCheckedChange={(checked) => setEditEntry({...editEntry, isBillable: checked})}
                />
                <Label htmlFor="edit-billable">Billable</Label>
              </div>
              
              {editEntry.isBillable && (
                <div className="flex-1">
                  <Label htmlFor="edit-hourly-rate">Hourly Rate ($)</Label>
                  <Input
                    id="edit-hourly-rate"
                    type="number"
                    step="0.01"
                    value={editEntry.hourlyRate}
                    onChange={(e) => setEditEntry({...editEntry, hourlyRate: parseFloat(e.target.value) || 0})}
                  />
                </div>
              )}
            </div>
            
            <div className="flex justify-end space-x-2">
              <Button variant="outline" onClick={() => setIsEditEntryOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleEditEntry}>
                Update Entry
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default TimeTracking;
