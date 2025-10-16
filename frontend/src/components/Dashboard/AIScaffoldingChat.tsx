import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Brain, Send, ArrowRight, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';

interface AIScaffoldingChatProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectName: string;
  onProjectCreated: (project: any) => void;
  onAIGeneratedContent?: (name: string, description: string) => void;
}

interface ScaffoldingStep {
  step_id: string;
  question: string;
  type: string;
  options?: string[];
  required: boolean;
  help_text?: string;
}

interface ScaffoldingSession {
  session_id: string;
  user_id: string;
  project_name: string;
  current_step: number;
  answers: Record<string, any>;
  completed: boolean;
  created_at: string;
  updated_at: string;
}

interface ScaffoldingResponse {
  status: string;
  next_step?: ScaffoldingStep;
  progress?: string;
  project_structure?: any;
  session: ScaffoldingSession;
  fallback?: boolean;
}

const AIScaffoldingChat: React.FC<AIScaffoldingChatProps> = ({
  open,
  onOpenChange,
  projectName,
  onProjectCreated,
  onAIGeneratedContent
}) => {
  const [session, setSession] = useState<ScaffoldingSession | null>(null);
  const [currentStep, setCurrentStep] = useState<ScaffoldingStep | null>(null);
  const [currentAnswer, setCurrentAnswer] = useState<string>('');
  const [isLoading, setIsLoading] = useState(false);
  const [progress, setProgress] = useState<string>('0/8');
  const [conversation, setConversation] = useState<Array<{
    id: string;
    type: 'ai' | 'user';
    content: string;
    timestamp: Date;
  }>>([]);
  const [projectStructure, setProjectStructure] = useState<any>(null);
  const [isCreatingProject, setIsCreatingProject] = useState(false);
  const [needsProjectDefinition, setNeedsProjectDefinition] = useState(false);

  useEffect(() => {
    if (open) {
      if (!projectName.trim()) {
        // Start with project definition mode
        setNeedsProjectDefinition(true);
        setConversation([{
          id: '1',
          type: 'ai',
          content: "Hello! I'm your AI project architect. I can help you create a comprehensive project structure. Let's start by understanding your project idea. What kind of project are you thinking about?",
          timestamp: new Date()
        }]);
      } else {
        // Start normal scaffolding session
        setNeedsProjectDefinition(false);
        startScaffoldingSession();
      }
    }
  }, [open, projectName]);

  const startScaffoldingSession = async () => {
    setIsLoading(true);
    try {
      const response: ScaffoldingResponse = await api.startScaffoldingSession({
        project_name: projectName
      });
      
      setSession(response.session);
      setCurrentStep(response.next_step || null);
      setProgress(response.progress || '1/8');
      
      // Add initial AI message
      setConversation([{
        id: '1',
        type: 'ai',
        content: `Hello! I'm your AI project architect. I'll help you create a comprehensive project structure for "${projectName}". Let's start by understanding your project better.`,
        timestamp: new Date()
      }]);
      
    } catch (error) {
      console.error('Failed to start scaffolding session:', error);
      toast({
        title: 'Error',
        description: 'Failed to start AI scaffolding session.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleProjectDefinition = async (userInput: string) => {
    setIsLoading(true);
    
    // Add user message to conversation
    const userMessage = {
      id: Date.now().toString(),
      type: 'user' as const,
      content: userInput,
      timestamp: new Date()
    };
    setConversation(prev => [...prev, userMessage]);

    try {
      // Call AI to generate project name and description
      const data = await api.generateProjectInfo(userInput);
      const { project_name, project_description } = data;
      
      // Add AI response to conversation
      const aiMessage = {
        id: (Date.now() + 1).toString(),
        type: 'ai' as const,
        content: `Great! Based on your description, I suggest:\n\n**Project Name:** ${project_name}\n**Description:** ${project_description}\n\nWould you like to proceed with this, or would you like to refine it?`,
        timestamp: new Date()
      };
      setConversation(prev => [...prev, aiMessage]);

      // Call the callback to update the form
      if (onAIGeneratedContent) {
        onAIGeneratedContent(project_name, project_description);
      }

      // Switch to normal scaffolding mode
      setNeedsProjectDefinition(false);
      
      // Start the scaffolding session with the generated name
      setTimeout(async () => {
        try {
          const response: ScaffoldingResponse = await api.startScaffoldingSession({
            project_name: project_name
          });
          
          setSession(response.session);
          setCurrentStep(response.next_step || null);
          setProgress(response.progress || '1/8');
          
          // Add scaffolding start message
          const scaffoldingMessage = {
            id: (Date.now() + 2).toString(),
            type: 'ai' as const,
            content: `Perfect! Now let's dive deeper into your project structure. I'll ask you a few questions to create a comprehensive plan.`,
            timestamp: new Date()
          };
          setConversation(prev => [...prev, scaffoldingMessage]);
          
        } catch (error) {
          console.error('Failed to start scaffolding session:', error);
          toast({
            title: 'Error',
            description: 'Failed to start AI scaffolding session.',
            variant: 'destructive',
          });
        }
      }, 1000);
    } catch (error) {
      console.error('Failed to generate project info:', error);
      const errorMessage = {
        id: (Date.now() + 1).toString(),
        type: 'ai' as const,
        content: "I'm sorry, I couldn't generate project information right now. Please try again or manually enter your project details.",
        timestamp: new Date()
      };
      setConversation(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmitAnswer = async () => {
    if (!currentAnswer.trim() || isLoading) return;

    if (needsProjectDefinition) {
      await handleProjectDefinition(currentAnswer);
    } else {
      // Normal scaffolding flow
      const userMessage = {
        id: Date.now().toString(),
        type: 'user' as const,
        content: currentAnswer,
        timestamp: new Date()
      };
      setConversation(prev => [...prev, userMessage]);

      try {
        const response = await api.processScaffoldingAnswer(session!.session_id, { answer: currentAnswer });
        
        if (response.status === 'completed') {
          setProjectStructure(response.project_structure);
          setCurrentStep(null);
        } else {
          setCurrentStep(response.next_step || null);
          setProgress(response.progress || '0/8');
        }
        
        setSession(response.session);
      } catch (error) {
        console.error('Failed to process answer:', error);
        toast({
          title: 'Error',
          description: 'Failed to process your answer.',
          variant: 'destructive',
        });
      }
    }
    
    setCurrentAnswer('');
  };

  const handleCreateProject = async () => {
    if (!projectStructure || !session) return;
    
    setIsCreatingProject(true);
    try {
      // Convert AI structure to project format
      const phases = projectStructure.phases.map((phase: any) => ({
        name: phase.name,
        description: phase.description,
        status: phase.status,
        order: phase.order,
        sub_phases: phase.subPhases?.map((subPhase: any) => ({
          name: subPhase.name,
          description: subPhase.description,
          status: subPhase.status,
          order: subPhase.order,
          tasks: subPhase.tasks?.map((task: any) => ({
            title: task.title,
            description: task.description,
            status: task.status,
            priority: task.priority || 'medium',
            estimated_hours: task.estimated_hours || 4
          })) || []
        })) || []
      }));

      const createdProject = await api.createProject({
        name: session.project_name,
        description: session.answers.project_overview || 'AI-generated project',
        isTeamProject: true,
        status: "planning",
        phases: phases,
        team_role: 'owner',
      });

      onProjectCreated(createdProject);
      onOpenChange(false);
      
      toast({
        title: 'Project Created Successfully!',
        description: `${session.project_name} has been created with AI-generated structure.`,
      });
      
    } catch (error) {
      console.error('Failed to create project:', error);
      toast({
        title: 'Error',
        description: 'Failed to create project. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsCreatingProject(false);
    }
  };

  const renderInputField = () => {
    if (!currentStep) return null;

    switch (currentStep.type) {
      case 'text':
        return (
          <Textarea
            value={currentAnswer}
            onChange={(e) => setCurrentAnswer(e.target.value)}
            placeholder="Type your answer..."
            className="min-h-[80px]"
            disabled={isLoading}
          />
        );
      
      case 'number':
        return (
          <Input
            type="number"
            value={currentAnswer}
            onChange={(e) => setCurrentAnswer(e.target.value)}
            placeholder="Enter a number..."
            disabled={isLoading}
          />
        );
      
      case 'choice':
        return (
          <Select value={currentAnswer} onValueChange={setCurrentAnswer} disabled={isLoading}>
            <SelectTrigger>
              <SelectValue placeholder="Select an option..." />
            </SelectTrigger>
            <SelectContent>
              {currentStep.options?.map((option) => (
                <SelectItem key={option} value={option}>
                  {option}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        );
      
      default:
        return (
          <Input
            value={currentAnswer}
            onChange={(e) => setCurrentAnswer(e.target.value)}
            placeholder="Type your answer..."
            disabled={isLoading}
          />
        );
    }
  };

  const renderProjectStructure = () => {
    if (!projectStructure) return null;

    return (
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <CheckCircle className="w-5 h-5 text-green-500" />
          <h3 className="text-lg font-semibold">Generated Project Structure</h3>
        </div>
        
        <div className="space-y-3">
          {projectStructure.phases?.map((phase: any, index: number) => (
            <Card key={index} className="border-l-4 border-l-blue-500">
              <CardContent className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-semibold">{phase.name}</h4>
                  <Badge variant="outline">{phase.estimated_duration}</Badge>
                </div>
                <p className="text-sm text-muted-foreground mb-3">{phase.description}</p>
                
                <div className="space-y-2">
                  {phase.subPhases?.map((subPhase: any, subIndex: number) => (
                    <div key={subIndex} className="ml-4 border-l-2 border-l-gray-200 pl-3">
                      <div className="flex items-center justify-between mb-1">
                        <h5 className="text-sm font-medium">{subPhase.name}</h5>
                        <Badge variant="secondary" className="text-xs">
                          {subPhase.estimated_duration}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground mb-2">{subPhase.description}</p>
                      
                      <div className="space-y-1">
                        {subPhase.tasks?.slice(0, 3).map((task: any, taskIndex: number) => (
                          <div key={taskIndex} className="ml-2 text-xs text-muted-foreground">
                            • {task.title}
                          </div>
                        ))}
                        {subPhase.tasks?.length > 3 && (
                          <div className="ml-2 text-xs text-muted-foreground">
                            +{subPhase.tasks.length - 3} more tasks
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {projectStructure.recommendations && (
          <Card className="border-l-4 border-l-green-500">
            <CardContent className="p-4">
              <h4 className="font-semibold mb-2">AI Recommendations</h4>
              <div className="space-y-2 text-sm">
                <div>
                  <strong>Team Structure:</strong> {projectStructure.recommendations.team_structure}
                </div>
                <div>
                  <strong>Key Risks:</strong> {projectStructure.recommendations.risks?.join(', ')}
                </div>
                <div>
                  <strong>Success Metrics:</strong> {projectStructure.recommendations.success_metrics?.join(', ')}
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        <Button 
          onClick={handleCreateProject} 
          disabled={isCreatingProject}
          className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
        >
          {isCreatingProject ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Creating Project...
            </>
          ) : (
            <>
              <CheckCircle className="w-4 h-4 mr-2" />
              Create Project with This Structure
            </>
          )}
        </Button>
      </div>
    );
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[700px] h-[600px] flex flex-col">
        <DialogHeader>
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-500 rounded-lg flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <div>
              <DialogTitle className="flex items-center space-x-2">
                <span>AI Project Scaffolding</span>
                <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">
                  Interactive
                </Badge>
              </DialogTitle>
              <DialogDescription>
                Let AI help you create a comprehensive project structure
              </DialogDescription>
            </div>
          </div>
        </DialogHeader>

        <div className="flex-1 flex flex-col space-y-4">
          {/* Progress Bar */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span>Progress</span>
              <span className="font-medium">{progress}</span>
            </div>
            <Progress value={parseInt(progress.split('/')[0]) * (100 / 8)} className="h-2" />
          </div>

          {/* Conversation Area */}
          <div className="flex-1 overflow-y-auto space-y-4 pr-2">
            {conversation.map((message) => (
              <div
                key={message.id}
                className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] p-3 rounded-lg ${
                    message.type === 'user'
                      ? 'bg-blue-500 text-white'
                      : 'bg-gray-100 dark:bg-gray-800'
                  }`}
                >
                  <p className="text-sm">{message.content}</p>
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 dark:bg-gray-800 p-3 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span className="text-sm">AI is thinking...</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Project Structure Display */}
          {projectStructure && (
            <div className="border-t pt-4">
              {renderProjectStructure()}
            </div>
          )}

          {/* Input Area */}
          {!projectStructure && (
            <div className="border-t pt-4 space-y-3">
              {needsProjectDefinition ? (
                <>
                  <div className="flex items-start space-x-2 p-2 bg-blue-50 dark:bg-blue-950/20 rounded-lg">
                    <AlertCircle className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
                    <p className="text-xs text-blue-700 dark:text-blue-300">
                      Tell me about your project idea. I'll help you define a name and description.
                    </p>
                  </div>
                  
                  <div className="space-y-2">
                    <Label className="text-sm font-medium">Describe your project idea</Label>
                    <Textarea
                      value={currentAnswer}
                      onChange={(e) => setCurrentAnswer(e.target.value)}
                      placeholder="e.g., I want to build a mobile app for tracking fitness goals, or I need a web platform for managing team projects..."
                      rows={3}
                      className="resize-none"
                    />
                  </div>
                  
                  <Button
                    onClick={handleSubmitAnswer}
                    disabled={!currentAnswer.trim() || isLoading}
                    className="w-full bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600"
                  >
                    {isLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating...
                      </>
                    ) : (
                      <>
                        Generate Project Info
                        <ArrowRight className="w-4 h-4 ml-2" />
                      </>
                    )}
                  </Button>
                </>
              ) : currentStep ? (
                <>
                  {currentStep.help_text && (
                    <div className="flex items-start space-x-2 p-2 bg-blue-50 dark:bg-blue-950/20 rounded-lg">
                      <AlertCircle className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
                      <p className="text-xs text-blue-700 dark:text-blue-300">{currentStep.help_text}</p>
                    </div>
                  )}
                  
                  <div className="space-y-2">
                    <Label className="text-sm font-medium">{currentStep.question}</Label>
                    {renderInputField()}
                  </div>
                  
                  <Button
                    onClick={handleSubmitAnswer}
                    disabled={!currentAnswer.trim() || isLoading}
                    className="w-full bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600"
                  >
                    {isLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Processing...
                      </>
                    ) : (
                      <>
                        Continue
                        <ArrowRight className="w-4 h-4 ml-2" />
                      </>
                    )}
                  </Button>
                </>
              ) : null}
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default AIScaffoldingChat;
