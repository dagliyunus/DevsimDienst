
import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Switch } from '@/components/ui/switch';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Brain, Users, Zap, User, AlertCircle, MessageSquare } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { validateProjectName, validateDescription } from '@/lib/utils';
import AIScaffoldingChat from './AIScaffoldingChat';
import { Badge } from '@/components/ui/badge';

interface CreateProjectModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onProjectCreate: (project: {
    name: string;
    description: string;
    isTeamProject: boolean;
    useAIScaffolding: boolean;
    creationMode: 'manual' | 'ai';
    teamRole?: 'owner' | 'team_lead' | 'project_manager' | 'member'; 
  }) => void;
}

const CreateProjectModal: React.FC<CreateProjectModalProps> = ({ 
  open, 
  onOpenChange, 
  onProjectCreate 
}) => {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [isTeamProject, setIsTeamProject] = useState(false);
  const [useAIScaffolding, setUseAIScaffolding] = useState(true);
  const [creationMode, setCreationMode] = useState<'manual' | 'ai'>('ai');
  const [isLoading, setIsLoading] = useState(false);
  const [teamRole, setTeamRole] = useState<'owner' | 'team_lead' | 'project_manager' | 'member'>('owner');
  const [errors, setErrors] = useState<{ name?: string; description?: string }>({});
  const [isAIScaffoldingOpen, setIsAIScaffoldingOpen] = useState(false);
  const [aiGeneratedFields, setAiGeneratedFields] = useState<{ name: boolean; description: boolean }>({ name: false, description: false });

  const handleAIGeneratedContent = (generatedName: string, generatedDescription: string) => {
    setName(generatedName);
    setDescription(generatedDescription);
    setAiGeneratedFields({ name: true, description: true });
    // Clear any existing errors for these fields
    setErrors(prev => ({ ...prev, name: undefined, description: undefined }));
  };

  const validateForm = () => {
    const newErrors: { name?: string; description?: string } = {};
    
    const nameError = validateProjectName(name);
    if (nameError) newErrors.name = nameError;
    
    const descriptionError = validateDescription(description);
    if (descriptionError) newErrors.description = descriptionError;
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      toast({
        title: "Validation Error",
        description: "Please fix the errors in the form.",
        variant: "destructive",
      });
      return;
    }

    setIsLoading(true);

    try {
      await onProjectCreate({
        name,
        description,
        isTeamProject,
        useAIScaffolding: creationMode === 'ai' ? useAIScaffolding : false,
        creationMode,
        teamRole: isTeamProject ? teamRole : undefined,   
      });

      // Reset form
      setName('');
      setDescription('');
      setIsTeamProject(false);
      setUseAIScaffolding(true);
      setCreationMode('ai');
      setTeamRole('owner');
      setErrors({});
      onOpenChange(false);
    } catch (error) {
      console.error('Project creation failed:', error);
      // Error handling is done in the parent component
    } finally {
      setIsLoading(false);
    }
  };

  const handleNameChange = (value: string) => {
    setName(value);
    if (errors.name) {
      const nameError = validateProjectName(value);
      setErrors(prev => ({ ...prev, name: nameError || undefined }));
    }
  };

  const handleDescriptionChange = (value: string) => {
    setDescription(value);
    if (errors.description) {
      const descriptionError = validateDescription(value);
      setErrors(prev => ({ ...prev, description: descriptionError || undefined }));
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[95vw] md:max-w-[800px] lg:max-w-[900px] xl:max-w-[1000px] max-h-[90vh] overflow-y-auto p-6 md:p-8">
        <DialogHeader>
          <DialogTitle className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">
            Create New Project
          </DialogTitle>
          <DialogDescription>
            Set up a new project with AI-powered scaffolding and team collaboration features.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-6 md:space-y-8">
          {/* Project Name and Description in a grid layout */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 md:gap-6">
            <div className="space-y-2">
              <Label htmlFor="project-name">Project Name</Label>
              <div className="relative">
                <Input
                  id="project-name"
                  placeholder="Enter project name"
                  value={name}
                  onChange={(e) => {
                    handleNameChange(e.target.value);
                    if (aiGeneratedFields.name) {
                      setAiGeneratedFields(prev => ({ ...prev, name: false }));
                    }
                  }}
                  maxLength={100}
                  required
                  className={errors.name ? 'border-red-500' : ''}
                />
                {aiGeneratedFields.name && (
                  <div className="absolute right-2 top-1/2 transform -translate-y-1/2">
                    <Badge variant="secondary" className="text-xs bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
                      AI Generated
                    </Badge>
                  </div>
                )}
              </div>
              {errors.name && (
                <div className="flex items-center space-x-2 text-sm text-red-600">
                  <AlertCircle className="w-4 h-4" />
                  <span>{errors.name}</span>
                </div>
              )}
              <p className="text-xs text-muted-foreground">
                {name.length}/100 characters
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="project-description">Description</Label>
              <div className="relative">
                <Textarea
                  id="project-description"
                  placeholder="Describe your project goals and requirements"
                  value={description}
                  onChange={(e) => {
                    handleDescriptionChange(e.target.value);
                    if (aiGeneratedFields.description) {
                      setAiGeneratedFields(prev => ({ ...prev, description: false }));
                    }
                  }}
                  maxLength={500}
                  rows={3}
                  required
                  className={errors.description ? 'border-red-500' : ''}
                />
                {aiGeneratedFields.description && (
                  <div className="absolute right-2 top-2">
                    <Badge variant="secondary" className="text-xs bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
                      AI Generated
                    </Badge>
                  </div>
                )}
              </div>
              {errors.description && (
                <div className="flex items-center space-x-2 text-sm text-red-600">
                  <AlertCircle className="w-4 h-4" />
                  <span>{errors.description}</span>
                </div>
              )}
              <p className="text-xs text-muted-foreground">
                {description.length}/500 characters
              </p>
            </div>
          </div>

          {/* Creation Mode Selection */}
          <div className="space-y-3 md:space-y-4">
            <Label className="text-base font-medium">Creation Mode</Label>
            <RadioGroup value={creationMode} onValueChange={(value) => setCreationMode(value as 'manual' | 'ai')}>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="flex items-center space-x-3 p-4 border border-border rounded-lg hover:bg-muted/30 transition-colors">
                  <RadioGroupItem value="ai" id="ai-mode" />
                  <div className="flex items-center space-x-3 flex-1">
                    <div className="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-blue-500 to-purple-500 rounded-lg flex items-center justify-center">
                      <Brain className="w-4 h-4 md:w-5 md:h-5 text-white" />
                    </div>
                    <div>
                      <Label htmlFor="ai-mode" className="text-sm font-medium cursor-pointer">
                        AI-Assisted Creation
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        Let AI generate phases and tasks
                      </p>
                    </div>
                  </div>
                </div>
                <div className="flex items-center space-x-3 p-4 border border-border rounded-lg hover:bg-muted/30 transition-colors">
                  <RadioGroupItem value="manual" id="manual-mode" />
                  <div className="flex items-center space-x-3 flex-1">
                    <div className="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-green-500 to-blue-500 rounded-lg flex items-center justify-center">
                      <User className="w-4 h-4 md:w-5 md:h-5 text-white" />
                    </div>
                    <div>
                      <Label htmlFor="manual-mode" className="text-sm font-medium cursor-pointer">
                        Manual Creation
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        Create phases and tasks manually
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </RadioGroup>
          </div>

          {/* Project Type Selection */}
          <div className="space-y-4 md:space-y-5">
            <div className="flex items-center justify-between p-4 md:p-5 border border-border rounded-lg bg-muted/50 hover:bg-muted/70 transition-colors">
              <div className="flex items-center space-x-3 md:space-x-4">
                <div className="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
                  <Users className="w-4 h-4 md:w-5 md:h-5 text-white" />
                </div>
                <div>
                  <Label htmlFor="team-project" className="text-sm font-medium">
                    Team Project
                  </Label>
                  <p className="text-xs text-muted-foreground">
                    Enable collaboration and team chat
                  </p>
                </div>
              </div>
              <Switch
                id="team-project"
                checked={isTeamProject}
                onCheckedChange={setIsTeamProject}
              />
            </div>

            {isTeamProject && (
              <div className="mt-4">
                <Label htmlFor="team-role" className="block mb-2">Your Role in the Team</Label>
                <select
                  id="team-role"
                  value={teamRole}
                  onChange={e => setTeamRole(e.target.value as 'owner' | 'team_lead' | 'project_manager' | 'member')}
                  className="w-full p-2 border rounded focus:outline-none"
                >
                  <option value="owner">Owner</option>
                  <option value="team_lead">Team Lead</option>
                  <option value="project_manager">Project Manager</option>
                  <option value="member">Team Member</option>
                </select>
                <p className="text-xs text-muted-foreground mt-1">
                  As the project creator, you'll have full access to all features including AI Assistant.
                </p>
              </div>
            )}

            {creationMode === 'ai' && (
              <div className="space-y-3 md:space-y-4">
                <div className="flex items-center justify-between p-4 md:p-5 border border-border rounded-lg bg-muted/50 hover:bg-muted/70 transition-colors">
                  <div className="flex items-center space-x-3 md:space-x-4">
                    <div className="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-blue-500 to-purple-500 rounded-lg flex items-center justify-center">
                      <Brain className="w-4 h-4 md:w-5 md:h-5 text-white" />
                    </div>
                    <div>
                      <Label htmlFor="ai-scaffolding" className="text-sm font-medium">
                        AI Project Scaffolding
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        Let AI generate phases, tasks, and timelines
                      </p>
                    </div>
                  </div>
                  <Switch
                    id="ai-scaffolding"
                    checked={useAIScaffolding}
                    onCheckedChange={setUseAIScaffolding}
                  />
                </div>
                
                {useAIScaffolding && (
                  <div className="flex items-center justify-between p-4 md:p-5 border border-blue-200 rounded-lg bg-blue-50 dark:bg-blue-950/20 hover:bg-blue-100 dark:hover:bg-blue-950/30 transition-colors">
                    <div className="flex items-center space-x-3 md:space-x-4">
                      <div className="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-green-500 to-blue-500 rounded-lg flex items-center justify-center">
                        <MessageSquare className="w-4 h-4 md:w-5 md:h-5 text-white" />
                      </div>
                      <div>
                        <Label className="text-sm font-medium text-blue-900 dark:text-blue-100">
                          Interactive AI Chat
                        </Label>
                        <p className="text-xs text-blue-700 dark:text-blue-300">
                          {name.trim() && description.trim() 
                            ? "Chat with AI to gather requirements and generate structure"
                            : "Start with AI to help define your project name and description"
                          }
                        </p>
                      </div>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setIsAIScaffoldingOpen(true)}
                      className="border-blue-300 text-blue-700 hover:bg-blue-100 dark:border-blue-600 dark:text-blue-300 dark:hover:bg-blue-900/30"
                    >
                      {name.trim() && description.trim() ? "Start Chat" : "Start with AI"}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </div>

          {creationMode === 'ai' && useAIScaffolding && (
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20 p-3 md:p-4 rounded-lg border border-purple-200 dark:border-purple-800">
              <div className="flex items-center space-x-2 mb-2">
                <Zap className="w-4 h-4 text-purple-600" />
                <span className="text-sm font-medium text-purple-900 dark:text-purple-100">AI Scaffolding Preview</span>
              </div>
              <p className="text-xs text-purple-700 dark:text-purple-300">
                {name.trim() && description.trim() 
                  ? "AI will analyze your description and automatically generate: project phases, task breakdowns, timeline estimates, and resource recommendations."
                  : "Start with AI to help define your project name and description, then generate comprehensive project structure with phases, tasks, and timelines."
                }
              </p>
            </div>
          )}

          <div className="flex space-x-3 pt-3 md:pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="flex-1"
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={isLoading || !name.trim() || !description.trim()}
              className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              {isLoading ? "Creating..." : "Create Project"}
            </Button>
          </div>
        </form>
      </DialogContent>
      
      <AIScaffoldingChat
        open={isAIScaffoldingOpen}
        onOpenChange={setIsAIScaffoldingOpen}
        projectName={name}
        onProjectCreated={onProjectCreate}
        onAIGeneratedContent={handleAIGeneratedContent}
      />
    </Dialog>
  );
};

export default CreateProjectModal;
