import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Phase, Task } from '@/types';
import { useAuth } from '@/contexts/AuthContext';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';

interface AddTaskModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  phases: Phase[];
  projectId: string;
  onTaskCreate: (task: Omit<Task, 'id' | 'createdAt' | 'updatedAt'>) => void;
}

interface TeamMember {
  id: string;
  name: string;
  email: string;
  avatar?: string;
  project_role: string;
}

const AddTaskModal: React.FC<AddTaskModalProps> = ({ 
  open, 
  onOpenChange, 
  phases, 
  projectId,
  onTaskCreate 
}) => {
  const { user } = useAuth();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState<Task['priority']>('medium');
  const [phaseId, setPhaseId] = useState<string>('');
  const [subPhaseId, setSubPhaseId] = useState<string>('');
  const [dueDate, setDueDate] = useState('');
  const [assignedToId, setAssignedToId] = useState<string>('unassigned');
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingTeam, setIsLoadingTeam] = useState(false);

  const selectedPhase = phases.find(p => p.id === phaseId);

  // Fetch team members when modal opens
  useEffect(() => {
    if (open && projectId) {
      fetchTeamMembers();
    }
  }, [open, projectId]);

  const fetchTeamMembers = async () => {
    try {
      setIsLoadingTeam(true);
      const response = await api.getProjectTeam(projectId);
      const teamMembers = response.map((member: any) => ({
        id: member.id || member.user_id,
        name: member.name || 'Unknown User',
        email: member.email || '',
        avatar: member.avatar || undefined,
        project_role: member.project_role || member.role || 'member'
      }));
      setTeamMembers(teamMembers);
    } catch (error) {
      console.error('Failed to fetch team members:', error);
      toast({
        title: "Error",
        description: "Failed to load team members",
        variant: "destructive",
      });
    } finally {
      setIsLoadingTeam(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;

    setIsLoading(true);

    try {
      const assignedUser = assignedToId && assignedToId !== 'unassigned' ? teamMembers.find(m => m.id === assignedToId) : user;
      
      const newTask: Omit<Task, 'id' | 'createdAt' | 'updatedAt'> = {
        projectId: projectId,
        phaseId: phaseId || undefined,
        subPhaseId: subPhaseId || undefined,
        title: title.trim(),
        description: description.trim(),
        status: 'todo',
        priority,
        assignedTo: assignedUser!,
        dueDate: dueDate || undefined
      };

      onTaskCreate(newTask);

      toast({
        title: "Task created successfully!",
        description: `${title} has been added to your project.`,
      });

      // Reset form
      setTitle('');
      setDescription('');
      setPriority('medium');
      setPhaseId('');
      setSubPhaseId('');
      setDueDate('');
      setAssignedToId('unassigned');
      onOpenChange(false);
    } catch (error) {
      toast({
        title: "Error creating task",
        description: "Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle className="text-xl font-bold">Add New Task</DialogTitle>
          <DialogDescription>
            Create a new task for your project.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="task-title">Task Title</Label>
            <Input
              id="task-title"
              placeholder="Enter task title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="task-description">Description</Label>
            <Textarea
              id="task-description"
              placeholder="Describe the task details"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="task-priority">Priority</Label>
              <Select value={priority} onValueChange={(value) => setPriority(value as Task['priority'])}>
                <SelectTrigger>
                  <SelectValue placeholder="Select priority" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="urgent">Urgent</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="task-phase">Phase</Label>
              <Select
                value={phaseId}
                onValueChange={value => {
                  setPhaseId(value);
                  setSubPhaseId(''); 
                }}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select phase" />
                </SelectTrigger>
                <SelectContent>
                  {phases && phases.length > 0 ? (
                    phases.map((phase) => (
                      <SelectItem key={phase.id} value={phase.id}>
                        {phase.name || 'Unnamed Phase'}
                      </SelectItem>
                    ))
                  ) : (
                    <SelectItem value="no-phases" disabled>
                      No phases available
                    </SelectItem>
                  )}
                </SelectContent>
              </Select>
            </div>
          </div>

          {selectedPhase && selectedPhase.subPhases && selectedPhase.subPhases.length > 0 && (
            <div className="space-y-2">
              <Label htmlFor="task-subphase">Subphase (Optional)</Label>
              <Select value={subPhaseId} onValueChange={setSubPhaseId}>
                <SelectTrigger>
                  <SelectValue placeholder="Select subphase" />
                </SelectTrigger>
                <SelectContent>
                  {selectedPhase.subPhases && selectedPhase.subPhases.length > 0 ? (
                    selectedPhase.subPhases.map((sp) => (
                      <SelectItem key={sp.id} value={sp.id}>
                        {sp.name || 'Unnamed Subphase'}
                      </SelectItem>
                    ))
                  ) : (
                    <SelectItem value="no-subphases" disabled>
                      No subphases available
                    </SelectItem>
                  )}
                </SelectContent>
              </Select>
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="task-assignee">Assign To (Optional)</Label>
            <Select value={assignedToId} onValueChange={setAssignedToId}>
              <SelectTrigger>
                <SelectValue placeholder={isLoadingTeam ? "Loading team members..." : "Select team member"} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="unassigned">Unassigned</SelectItem>
                {isLoadingTeam ? (
                  <SelectItem value="loading" disabled>
                    Loading team members...
                  </SelectItem>
                ) : (
                  teamMembers.map((member) => (
                    <SelectItem key={member.id} value={member.id}>
                      <div className="flex items-center gap-2">
                        <Avatar className="w-6 h-6">
                          <AvatarImage src={member.avatar} />
                          <AvatarFallback>
                            {member.name && member.name.length > 0 ? member.name[0].toUpperCase() : 'U'}
                          </AvatarFallback>
                        </Avatar>
                        <div className="flex flex-col">
                          <span className="text-sm font-medium">{member.name || 'Unknown User'}</span>
                          <span className="text-xs text-muted-foreground">{member.project_role || 'member'}</span>
                        </div>
                      </div>
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="task-due-date">Due Date (Optional)</Label>
            <Input
              id="task-due-date"
              type="date"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
            />
          </div>

          <div className="flex space-x-3 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="flex-1"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={isLoading || !title.trim()}
              className="flex-1"
            >
              {isLoading ? "Creating..." : "Create Task"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default AddTaskModal;