
import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { Project } from '@/types';
import { Settings, Users, Bell, Shield, Trash2, MoreVertical, Crown, UserCheck, UserX, Edit } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';

interface ProjectSettingsProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  project: Project;
  onProjectUpdate?: (updates: Partial<Project>) => void;
  onProjectDelete?: () => void;
}

const ProjectSettings: React.FC<ProjectSettingsProps> = ({ 
  open, 
  onOpenChange, 
  project,
  onProjectUpdate,
  onProjectDelete
}) => {
  const [projectName, setProjectName] = useState(project.name);
  const [projectDescription, setProjectDescription] = useState(project.description);
  const [projectStatus, setProjectStatus] = useState(project.status);
  const [isTeamProject, setIsTeamProject] = useState(project.isTeamProject);
  
  // Notification settings
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [taskAssignments, setTaskAssignments] = useState(true);
  const [projectUpdates, setProjectUpdates] = useState(true);
  
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingSettings, setIsLoadingSettings] = useState(false);
  
  // Team management
  const [teamMembers, setTeamMembers] = useState<any[]>([]);
  const [isLoadingTeam, setIsLoadingTeam] = useState(false);
  const [selectedMemberForRoleChange, setSelectedMemberForRoleChange] = useState<any>(null);
  const [newRole, setNewRole] = useState<string>('');
  const [isRoleChangeModalOpen, setIsRoleChangeModalOpen] = useState(false);
  const { user } = useAuth();

  // Load notification settings and team members
  useEffect(() => {
    const loadData = async () => {
      try {
        // Load notification settings
        const settings = await api.getNotificationSettings();
        setEmailNotifications(settings.email_notifications);
        setTaskAssignments(settings.task_assignments);
        setProjectUpdates(settings.project_updates);
        
        // Load team members
        if (project.isTeamProject) {
          await loadTeamMembers();
        }
      } catch (error) {
        console.error('Failed to load data:', error);
      }
    };
    
    loadData();
  }, [project.isTeamProject, project.id]);

  const loadTeamMembers = async () => {
    setIsLoadingTeam(true);
    try {
      const response = await api.getProjectTeam(project.id);
      setTeamMembers(response);
    } catch (error) {
      console.error('Failed to load team members:', error);
      toast({
        title: "Error",
        description: "Failed to load team members.",
        variant: "destructive",
      });
    } finally {
      setIsLoadingTeam(false);
    }
  };

  const canManageTeam = () => {
    if (!user || !teamMembers.length) return false;
    
    const currentUserMember = teamMembers.find(member => member.user_id === user.id);
    if (!currentUserMember) return false;
    
    return ['project_manager', 'team_lead'].includes(currentUserMember.role);
  };

  const handleRoleChange = async () => {
    if (!selectedMemberForRoleChange || !newRole) return;
    
    try {
      await api.updateTeamMemberRole(project.id, selectedMemberForRoleChange.user_id, newRole);
      
      toast({
        title: "Role updated",
        description: `${selectedMemberForRoleChange.user.name}'s role has been updated to ${newRole}.`,
      });
      
      // Reload team members
      await loadTeamMembers();
      
      // Close modal
      setIsRoleChangeModalOpen(false);
      setSelectedMemberForRoleChange(null);
      setNewRole('');
    } catch (error) {
      console.error('Failed to update role:', error);
      toast({
        title: "Error",
        description: "Failed to update member role.",
        variant: "destructive",
      });
    }
  };

  const handleRemoveMember = async (memberId: string, memberName: string) => {
    if (!confirm(`Are you sure you want to remove ${memberName} from the team?`)) return;
    
    try {
      await api.removeTeamMember(project.id, memberId);
      
      toast({
        title: "Member removed",
        description: `${memberName} has been removed from the team.`,
      });
      
      // Reload team members
      await loadTeamMembers();
    } catch (error) {
      console.error('Failed to remove member:', error);
      toast({
        title: "Error",
        description: "Failed to remove team member.",
        variant: "destructive",
      });
    }
  };

  const getRoleDisplayName = (role: string) => {
    switch (role) {
      case 'project_manager': return 'Project Manager';
      case 'team_lead': return 'Team Lead';
      case 'member': return 'Member';
      default: return role;
    }
  };

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'project_manager': return 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200';
      case 'team_lead': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'member': return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const handleSaveNotificationSettings = async () => {
    setIsLoadingSettings(true);
    try {
      await api.updateNotificationSettings({
        email_notifications: emailNotifications,
        task_assignments: taskAssignments,
        project_updates: projectUpdates,
      });
      
      toast({
        title: "Notification settings saved",
        description: "Your notification preferences have been updated.",
      });
    } catch (error) {
      console.error('Failed to save notification settings:', error);
      toast({
        title: "Error saving notification settings",
        description: "Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsLoadingSettings(false);
    }
  };

  const handleSave = async () => {
    setIsLoading(true);
    try {
      
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      const updates = {
        name: projectName,
        description: projectDescription,
        status: projectStatus,
        isTeamProject,
        updatedAt: new Date().toISOString()
      };

      if (onProjectUpdate) {
        onProjectUpdate(updates);
      }

      toast({
        title: "Settings saved",
        description: "Project settings have been updated successfully.",
      });

      onOpenChange(false);
    } catch (error) {
      toast({
        title: "Error saving settings",
        description: "Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleDelete = async () => {
    if (window.confirm('Are you sure you want to delete this project? This action cannot be undone.')) {
      setIsLoading(true);
      try {
        // Call the actual API to delete the project
        await api.deleteProject(project.id);
        
        if (onProjectDelete) {
          onProjectDelete();
        }

        toast({
          title: "Project deleted",
          description: "The project has been permanently deleted.",
        });

        onOpenChange(false);
      } catch (error) {
        console.error('Failed to delete project:', error);
        toast({
          title: "Error deleting project",
          description: "Please try again.",
          variant: "destructive",
        });
      } finally {
        setIsLoading(false);
      }
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center space-x-2">
            <Settings className="w-5 h-5" />
            <span>Project Settings</span>
          </DialogTitle>
          <DialogDescription>
            Manage your project settings, team, and preferences.
          </DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="general" className="space-y-4">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="general">General</TabsTrigger>
            <TabsTrigger value="team">Team</TabsTrigger>
            <TabsTrigger value="notifications">Notifications</TabsTrigger>
            <TabsTrigger value="danger">Danger Zone</TabsTrigger>
          </TabsList>

          <TabsContent value="general" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Project Information</CardTitle>
                <CardDescription>Update your project details and status</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="project-name">Project Name</Label>
                  <Input
                    id="project-name"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    placeholder="Enter project name"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="project-description">Description</Label>
                  <Textarea
                    id="project-description"
                    value={projectDescription}
                    onChange={(e) => setProjectDescription(e.target.value)}
                    placeholder="Describe your project"
                    rows={3}
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="project-status">Status</Label>
                    <Select value={projectStatus} onValueChange={(value) => setProjectStatus(value as Project['status'])}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="planning">Planning</SelectItem>
                        <SelectItem value="active">Active</SelectItem>
                        <SelectItem value="on_hold">On Hold</SelectItem>
                        <SelectItem value="completed">Completed</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-2">
                    <Label>Project Type</Label>
                    <div className="flex items-center space-x-2">
                      <Switch
                        checked={isTeamProject}
                        onCheckedChange={setIsTeamProject}
                      />
                      <span className="text-sm">Team Project</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="team" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center space-x-2">
                  <Users className="w-5 h-5" />
                  <span>Team Management</span>
                </CardTitle>
                <CardDescription>Manage team members and their roles</CardDescription>
              </CardHeader>
              <CardContent>
                {!project.isTeamProject ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <Users className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p>This is not a team project</p>
                    <p className="text-sm">Enable team project to manage team members</p>
                  </div>
                ) : isLoadingTeam ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <Users className="w-12 h-12 mx-auto mb-4 opacity-50 animate-pulse" />
                    <p>Loading team members...</p>
                  </div>
                ) : teamMembers.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <Users className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p>No team members</p>
                    <p className="text-sm">Team members will appear here when they're added</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-medium">Team Members ({teamMembers.length})</h3>
                      {canManageTeam() && (
                        <Badge variant="outline" className="text-xs">
                          <Crown className="w-3 h-3 mr-1" />
                          You can manage team
                        </Badge>
                      )}
                    </div>
                    
                    <div className="space-y-3">
                      {teamMembers.map((member) => (
                        <div
                          key={member.user_id}
                          className="flex items-center justify-between p-3 rounded-lg border border-border bg-background/50 hover:bg-background/70 transition-colors"
                        >
                          <div className="flex items-center space-x-3">
                            <Avatar className="w-10 h-10">
                              <AvatarImage src={member.user.avatar} alt={member.user.name} />
                              <AvatarFallback className="font-medium">
                                {member.user.name?.charAt(0) || '?'}
                              </AvatarFallback>
                            </Avatar>
                            <div>
                              <div className="flex items-center gap-2">
                                <p className="font-medium text-foreground">{member.user.name}</p>
                                {member.user_id === user?.id && (
                                  <Badge variant="outline" className="text-xs">
                                    You
                                  </Badge>
                                )}
                              </div>
                              <p className="text-sm text-muted-foreground">{member.user.email}</p>
                            </div>
                          </div>
                          
                          <div className="flex items-center space-x-2">
                            <Badge className={getRoleBadgeColor(member.role)}>
                              {getRoleDisplayName(member.role)}
                            </Badge>
                            
                            {canManageTeam() && member.user_id !== user?.id && (
                              <DropdownMenu>
                                <DropdownMenuTrigger asChild>
                                  <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                                    <MoreVertical className="w-4 h-4" />
                                  </Button>
                                </DropdownMenuTrigger>
                                <DropdownMenuContent align="end">
                                  <DropdownMenuItem
                                    onClick={() => {
                                      setSelectedMemberForRoleChange(member);
                                      setNewRole(member.role);
                                      setIsRoleChangeModalOpen(true);
                                    }}
                                  >
                                    <Edit className="w-4 h-4 mr-2" />
                                    Change Role
                                  </DropdownMenuItem>
                                  <DropdownMenuItem
                                    onClick={() => handleRemoveMember(member.user_id, member.user.name)}
                                    className="text-red-600 dark:text-red-400"
                                  >
                                    <UserX className="w-4 h-4 mr-2" />
                                    Remove from Team
                                  </DropdownMenuItem>
                                </DropdownMenuContent>
                              </DropdownMenu>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                    
                    {!canManageTeam() && (
                      <div className="mt-4 p-3 rounded-lg bg-muted/50 border border-border">
                        <div className="flex items-center gap-2 text-sm text-muted-foreground">
                          <Shield className="w-4 h-4" />
                          <span>Only Project Managers and Team Leads can manage team members</span>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="notifications" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center space-x-2">
                  <Bell className="w-5 h-5" />
                  <span>Notification Settings</span>
                </CardTitle>
                <CardDescription>Configure how you receive project updates</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <Label className="text-base">Email notifications</Label>
                    <p className="text-sm text-muted-foreground">Receive updates via email</p>
                  </div>
                  <Switch
                    checked={emailNotifications}
                    onCheckedChange={setEmailNotifications}
                  />
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <Label className="text-base">Task assignments</Label>
                    <p className="text-sm text-muted-foreground">Get notified when tasks are assigned to you</p>
                  </div>
                  <Switch 
                    checked={taskAssignments}
                    onCheckedChange={setTaskAssignments}
                  />
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <Label className="text-base">Project updates</Label>
                    <p className="text-sm text-muted-foreground">Receive notifications about project milestones</p>
                  </div>
                  <Switch 
                    checked={projectUpdates}
                    onCheckedChange={setProjectUpdates}
                  />
                </div>

                <div className="pt-4 border-t">
                  <Button 
                    onClick={handleSaveNotificationSettings} 
                    disabled={isLoadingSettings}
                    className="w-full"
                  >
                    {isLoadingSettings ? "Saving..." : "Save Notification Settings"}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="danger" className="space-y-4">
            <Card className="border-red-200 dark:border-red-800">
              <CardHeader>
                <CardTitle className="text-lg flex items-center space-x-2 text-red-600 dark:text-red-400">
                  <Trash2 className="w-5 h-5" />
                  <span>Danger Zone</span>
                </CardTitle>
                <CardDescription>Irreversible and destructive actions</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="p-4 border border-red-200 dark:border-red-800 rounded-lg bg-red-50 dark:bg-red-950/20">
                    <h4 className="font-medium text-red-800 dark:text-red-200 mb-2">Delete Project</h4>
                    <p className="text-sm text-red-600 dark:text-red-300 mb-4">
                      Once you delete a project, there is no going back. This will permanently delete the project, all its data, tasks, and remove all team member access.
                    </p>
                    <Button 
                      variant="destructive" 
                      onClick={handleDelete}
                      disabled={isLoading}
                    >
                      {isLoading ? "Deleting..." : "Delete Project"}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        <div className="flex justify-end space-x-3 pt-4 border-t">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={handleSave} disabled={isLoading}>
            {isLoading ? "Saving..." : "Save Changes"}
          </Button>
        </div>
      </DialogContent>
      
      {/* Role Change Modal */}
      <Dialog open={isRoleChangeModalOpen} onOpenChange={setIsRoleChangeModalOpen}>
        <DialogContent className="sm:max-w-[400px]">
          <DialogHeader>
            <DialogTitle>Change Team Member Role</DialogTitle>
            <DialogDescription>
              Update the role for {selectedMemberForRoleChange?.user.name}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="new-role">New Role</Label>
              <Select value={newRole} onValueChange={setNewRole}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a role" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="project_manager">
                    <div className="flex items-center gap-2">
                      <Crown className="w-4 h-4 text-purple-500" />
                      <span>Project Manager</span>
                    </div>
                  </SelectItem>
                  <SelectItem value="team_lead">
                    <div className="flex items-center gap-2">
                      <UserCheck className="w-4 h-4 text-blue-500" />
                      <span>Team Lead</span>
                    </div>
                  </SelectItem>
                  <SelectItem value="member">
                    <div className="flex items-center gap-2">
                      <Users className="w-4 h-4 text-gray-500" />
                      <span>Member</span>
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="flex justify-end space-x-3 pt-4">
              <Button variant="outline" onClick={() => setIsRoleChangeModalOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleRoleChange} disabled={!newRole}>
                Update Role
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </Dialog>
  );
};

export default ProjectSettings;
