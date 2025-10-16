import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/contexts/AuthContext';
import { Brain, Send, Sparkles, Lock, AlertCircle } from 'lucide-react';
import { validateAIMessage, ProjectRoleInfo } from '@/lib/utils';
import { api } from '@/lib/api';
import { toast } from '@/hooks/use-toast';

interface AIAssistantProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  roleInfo: ProjectRoleInfo;
}

const AIAssistant: React.FC<AIAssistantProps> = ({ open, onOpenChange, projectId, roleInfo }) => {
  const { user } = useAuth(); 
  const [message, setMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [conversation, setConversation] = useState([
    {
      id: '1',
      role: 'assistant',
      content: `Hello ${user?.name}! I'm your AI project assistant. I have full context of your project and can help with strategic decisions, progress analysis, and recommendations. What would you like to discuss?`,
      timestamp: new Date().toISOString()
    }
  ]);

  // Don't render if user doesn't have lead permissions
  if (!roleInfo.isLead) {
    return null;
  }

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim() || isLoading) return;

    // Validate input
    const validationError = validateAIMessage(message);
    if (validationError) {
      toast({
        title: "Invalid input",
        description: validationError,
        variant: "destructive",
      });
      return;
    }

    const newUserMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: message,
      timestamp: new Date().toISOString()
    };

    setConversation(prev => [...prev, newUserMessage]);
    setIsLoading(true);
    setError(null);

    try {
      const data = await api.aiAssistant(projectId, message);

      const newAIMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.content || 'No response from assistant.',
        timestamp: new Date().toISOString()
      };

      setConversation(prev => [...prev, newAIMessage]);
      setMessage('');
    } catch (error) {
      console.error('AI request failed:', error);
      if (error instanceof Error) {
        setError(error.message);
      } else {
        setError('Network error. Please check your connection and try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const formatTime = (timestamp: string) =>
    new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] h-[600px] flex flex-col">
        <DialogHeader>
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <div>
              <DialogTitle className="flex items-center space-x-2">
                <span>AI Project Assistant</span>
                <Badge className="bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200">
                  <Lock className="w-3 h-3 mr-1" />
                  Lead Only
                </Badge>
              </DialogTitle>
              <DialogDescription>
                Context-aware AI assistance for project leadership and strategic decisions
              </DialogDescription>
            </div>
          </div>
        </DialogHeader>

        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {error && (
            <div className="flex items-center space-x-2 p-3 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded-lg">
              <AlertCircle className="w-4 h-4 text-red-600" />
              <span className="text-sm text-red-700 dark:text-red-300">{error}</span>
            </div>
          )}

          {conversation.map((msg) => (
            <div key={msg.id} className="flex space-x-3">
              <Avatar className="w-8 h-8 flex-shrink-0">
                <AvatarFallback className="bg-gradient-to-br from-purple-500 to-pink-500 text-white text-xs">
                  {msg.role === 'assistant' ? <Brain className="w-4 h-4" /> : user?.name.charAt(0)}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 space-y-1">
                <div className="flex items-center space-x-2">
                  <span className="text-sm font-medium">
                    {msg.role === 'assistant' ? 'AI Assistant' : user?.name}
                  </span>
                  {msg.role === 'assistant' && (
                    <Badge variant="secondary" className="text-xs">
                      <Sparkles className="w-3 h-3 mr-1" />
                      AI
                    </Badge>
                  )}
                  <span className="text-xs text-muted-foreground">
                    {formatTime(msg.timestamp)}
                  </span>
                </div>
                <div className={`text-sm p-3 rounded-lg max-w-lg ${
                  msg.role === 'assistant'
                    ? 'bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20 border border-purple-200 dark:border-purple-800'
                    : 'bg-muted'
                }`}>
                  {msg.content}
                </div>
              </div>
            </div>
          ))}

          {isLoading && (
            <div className="flex space-x-3">
              <Avatar className="w-8 h-8 flex-shrink-0">
                <AvatarFallback className="bg-gradient-to-br from-purple-500 to-pink-500 text-white">
                  <Brain className="w-4 h-4" />
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 space-y-1">
                <div className="flex items-center space-x-2">
                  <span className="text-sm font-medium">AI Assistant</span>
                  <Badge variant="secondary" className="text-xs">
                    <Sparkles className="w-3 h-3 mr-1" />
                    AI
                  </Badge>
                </div>
                <div className="bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20 border border-purple-200 dark:border-purple-800 p-3 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <div className="animate-pulse flex space-x-1">
                      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                    </div>
                    <span className="text-xs text-purple-600">AI is thinking...</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="border-t border-border pt-4">
          <form onSubmit={handleSendMessage} className="flex space-x-2">
            <Input
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Ask about project strategy, roadblocks, or get recommendations..."
              className="flex-1"
              disabled={isLoading}
              maxLength={500}
            />
            <Button 
              type="submit" 
              size="sm"
              className="px-4 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
              disabled={!message.trim() || isLoading}
            >
              <Send className="w-4 h-4" />
            </Button>
          </form>
          <div className="flex items-center justify-between mt-2">
            <p className="text-xs text-muted-foreground flex items-center">
              <Lock className="w-3 h-3 mr-1" />
              This AI assistant is private and only accessible to project leads
            </p>
            <p className="text-xs text-muted-foreground">
              {message.length}/500
            </p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default AIAssistant;