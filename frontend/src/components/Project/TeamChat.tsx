import React, { useState, useRef, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/contexts/AuthContext';
import { ChatMessage, User } from '@/types';
import { Send, Bot, Users, Plus, Lock, AlertCircle, Paperclip, X, Download, FileText, Image, File } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { 
  ProjectRoleInfo, 
  parseTeamMembers, 
  canAccessChat, 
  canManageTeam, 
  getPermissionMessage 
} from '@/lib/utils';
import { api } from '@/lib/api';
import AIAssistant from './AIAssistant';

const ROLES = [
  { value: 'member', label: 'Team Member' },
  { value: 'project_manager', label: 'Project Manager' },
  { value: 'team_lead', label: 'Team Lead' },
];

interface TeamChatProps {
  projectId: string;
  fetchProject?: () => void;
  roleInfo: ProjectRoleInfo;
}

const TeamChat: React.FC<TeamChatProps> = ({ projectId, fetchProject, roleInfo }) => {
  const { user } = useAuth();
  const [message, setMessage] = useState('');
  const [isAIOpen, setIsAIOpen] = useState(false);
  const [isAddUserOpen, setIsAddUserOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [allUsers, setAllUsers] = useState<User[]>([]);
  const [filteredUsers, setFilteredUsers] = useState<User[]>([]);
  const [selectedUserId, setSelectedUserId] = useState('');
  const [selectedRole, setSelectedRole] = useState('member');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [projectTeam, setProjectTeam] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<any[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [mentionQuery, setMentionQuery] = useState('');
  const [showMentionSuggestions, setShowMentionSuggestions] = useState(false);
  const [mentionIndex, setMentionIndex] = useState(-1);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Parse mentions from message content
  const parseMentions = (content: string) => {
    const mentionPattern = /@(\w+)/g;
    const mentions = [];
    let match;
    
    while ((match = mentionPattern.exec(content)) !== null) {
      mentions.push(match[1]);
    }
    
    return mentions;
  };

  // Handle mention suggestions
  const handleMentionInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setMessage(value);
    
    // Check for @ mentions
    const lastAtSymbol = value.lastIndexOf('@');
    if (lastAtSymbol !== -1) {
      const query = value.slice(lastAtSymbol + 1).split(' ')[0];
      setMentionQuery(query);
      setMentionIndex(lastAtSymbol);
      setShowMentionSuggestions(true);
    } else {
      setShowMentionSuggestions(false);
    }
  };

  // Insert mention
  const insertMention = (member: any) => {
    if (mentionIndex !== -1) {
      const beforeMention = message.slice(0, mentionIndex);
      const afterMention = message.slice(mentionIndex + mentionQuery.length + 1);
      const newMessage = `${beforeMention}@${member.user?.name || member.name} ${afterMention}`;
      setMessage(newMessage);
    }
    setShowMentionSuggestions(false);
    setMentionQuery('');
  };

  // File upload functions
  const handleFileUpload = async (files: FileList) => {
    setIsUploading(true);
    const uploadedAttachments = [];
    
    try {
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        
        // Validate file size (10MB limit)
        if (file.size > 10 * 1024 * 1024) {
          toast({
            title: "File too large",
            description: `${file.name} exceeds 10MB limit`,
            variant: "destructive"
          });
          continue;
        }
        
        // Create FormData
        const formData = new FormData();
        formData.append('file', file);
        
        // Upload file
        const response = await api.uploadChatFile(projectId, formData);
        uploadedAttachments.push(response);
      }
      
      setUploadedFiles(prev => [...prev, ...uploadedAttachments]);
      toast({
        title: "Files uploaded",
        description: `${uploadedAttachments.length} file(s) uploaded successfully`
      });
    } catch (error) {
      console.error('File upload error:', error);
      toast({
        title: "Upload failed",
        description: "Failed to upload one or more files",
        variant: "destructive"
      });
    } finally {
      setIsUploading(false);
    }
  };

  // Drag and drop handlers
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileUpload(files);
    }
  };

  // Remove uploaded file
  const removeFile = (index: number) => {
    setUploadedFiles(prev => prev.filter((_, i) => i !== index));
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // WebSocket connection
  useEffect(() => {
    if (!projectId || !canAccessChat(roleInfo)) return;

    const token = localStorage.getItem('authToken');
    if (!token) return;

    const ws = new WebSocket(`ws://localhost:8000/ws/chat/${projectId}?token=${token}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'message') {
          setMessages(prev => [...prev, {
            id: data.id,
            projectId,
            userId: data.user.id,
            user: data.user,
            content: data.content,
            timestamp: data.timestamp,
            type: 'message',
            mentions: data.mentions || [],
            attachments: data.attachments || []
          }]);
        } else if (data.type === 'system') {
          setMessages(prev => [...prev, {
            id: Date.now().toString(),
            projectId,
            userId: 'system',
            user: { id: 'system', name: 'System', email: '' },
            content: data.content,
            timestamp: data.timestamp,
            type: 'system',
            mentions: [],
            attachments: []
          }]);
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
    };

    return () => {
      ws.close();
    };
  }, [projectId, roleInfo]);

  useEffect(() => {
    const fetchTeam = async () => {
      try {
        const data = await api.getTeam(projectId);
        setProjectTeam(data || []);
        setError(null);
      } catch (error) {
        console.error('Failed to load team:', error);
        setError('Failed to load team members. Please try again.');
      }
    };

    const fetchMessages = async () => {
      try {
        const data = await api.getMessages(projectId);
        setMessages(data || []);
        setError(null);
      } catch (error) {
        console.error('Failed to load messages:', error);
        setError('Failed to load chat messages. Please try again.');
      }
    };

    if (projectId && canAccessChat(roleInfo)) {
      fetchTeam();
      fetchMessages();
    }
  }, [projectId, roleInfo]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim() && uploadedFiles.length === 0) return;
    if (isLoading || !isConnected) return;

    const messageToSend = message.trim();
    const attachments = uploadedFiles.map(file => file.attachment_id);
    
    setMessage('');
    setUploadedFiles([]);
    setIsLoading(true);

    try {
      // Send via WebSocket if connected
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ 
          content: messageToSend,
          attachments: attachments
        }));
      } else {
        // Fallback to REST API
        const savedMessage = await api.sendMessage(projectId, messageToSend, attachments);
        setMessages(prev => [...prev, savedMessage]);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      toast({ 
        title: 'Failed to send message', 
        description: 'Please try again.',
        variant: 'destructive' 
      });
    } finally {
      setIsLoading(false);
    }
  };

  const fetchUsers = async () => {
    try {
      // Start with an empty search to get some users
      const data = await api.searchUsers('a');
      setAllUsers(data);
    } catch (error) {
      console.error('Failed to fetch users:', error);
      toast({ 
        title: 'Failed to fetch users', 
        description: 'Unable to load user list for invitation.',
        variant: 'destructive' 
      });
    }
  };

  useEffect(() => {
    const searchUsers = async () => {
      if (searchQuery.length >= 2) {
        try {
          const data = await api.searchUsers(searchQuery);
          setFilteredUsers(data);
        } catch (error) {
          console.error('Failed to search users:', error);
          setFilteredUsers([]);
        }
      } else {
        setFilteredUsers([]);
      }
    };

    const timeoutId = setTimeout(searchUsers, 300); // Debounce search
    return () => clearTimeout(timeoutId);
  }, [searchQuery]);

  const handleAddUser = async () => {
    if (!selectedUserId) return;
    
    setIsLoading(true);
    try {
      await api.createInvitation(projectId, { 
        invited_user_id: selectedUserId, 
        role: selectedRole,
        message: `You've been invited to join the project team as a ${selectedRole.replace('_', ' ')}.`
      });
      toast({ 
        title: 'Invitation sent',
        description: 'The user will receive a notification to accept or decline the invitation.'
      });
      setIsAddUserOpen(false);
      setSelectedUserId('');
      setSelectedRole('member');
      setSearchQuery('');
      fetchProject?.();
    } catch (error) {
      console.error('Failed to send invitation:', error);
      toast({ 
        title: 'Failed to send invitation', 
        description: error instanceof Error ? error.message : 'Unknown error',
        variant: 'destructive'
      });
    } finally {
      setIsLoading(false);
    }
  };

  const formatTime = (timestamp: string) =>
    new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  // Parse team members for new response format
  const parsedTeamMembers = parseTeamMembers(projectTeam);

  // Check permissions
  const canChat = canAccessChat(roleInfo);
  const canManage = canManageTeam(roleInfo);
  


  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2">
        <Card className="border-0 bg-background/50 backdrop-blur h-[600px] flex flex-col">
          <CardHeader className="border-b border-border">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Users className="w-5 h-5" />
                <CardTitle>Team Chat</CardTitle>
                <div className="flex items-center space-x-2">
                  <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
                  <span className="text-xs text-muted-foreground">
                    {isConnected ? 'Connected' : 'Disconnected'}
                  </span>
                </div>
              </div>
              {canManage && roleInfo.isLead && (
                <Button variant="outline" size="sm" onClick={() => setIsAIOpen(true)}>
                  <Bot className="w-4 h-4 mr-1" /> AI Assistant
                </Button>
              )}
            </div>
          </CardHeader>
          
          {error && (
            <div className="p-4 border-b border-border">
              <div className="flex items-center space-x-2 p-3 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded-lg">
                <AlertCircle className="w-4 h-4 text-red-600" />
                <span className="text-sm text-red-700 dark:text-red-300">{error}</span>
              </div>
            </div>
          )}

          {!canChat ? (
            <div className="flex-1 flex items-center justify-center p-8">
              <div className="text-center">
                <Lock className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium mb-2">Chat Not Available</h3>
                <p className="text-muted-foreground">
                  {getPermissionMessage(roleInfo, 'chat')}
                </p>
              </div>
            </div>
          ) : (
            <>
              <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map(msg => (
                  <div key={msg.id} className="flex space-x-3">
                    <Avatar className="w-8 h-8">
                      <AvatarImage src={msg.user?.avatar} />
                      <AvatarFallback>{msg.type === 'system' ? 'S' : msg.user?.name?.[0] || 'U'}</AvatarFallback>
                    </Avatar>
                    <div className="flex-1 space-y-1">
                      <div className="flex items-center space-x-2">
                        <span className="text-sm font-medium">
                          {msg.type === 'system' ? 'System' : msg.user?.name || 'Unknown User'}
                        </span>
                        {msg.type === 'system' && (
                          <Badge variant="secondary" className="text-xs">
                            System
                          </Badge>
                        )}
                        <span className="text-xs text-muted-foreground">{formatTime(msg.timestamp)}</span>
                      </div>
                      <div
                        className={`text-sm p-3 rounded-lg max-w-lg ${
                          msg.type === 'system'
                            ? 'bg-blue-50 dark:bg-blue-950/20 text-blue-900 dark:text-blue-100'
                            : msg.userId === user?.id
                            ? 'bg-primary text-primary-foreground ml-auto'
                            : 'bg-muted'
                        }`}
                      >
                        {/* Render message content with highlighted mentions */}
                        {msg.content.split(/(@\w+)/).map((part, index) => {
                          if (part.startsWith('@')) {
                            return (
                              <span key={index} className="text-blue-600 dark:text-blue-400 font-medium">
                                {part}
                              </span>
                            );
                          }
                          return part;
                        })}
                        
                        {/* Render file attachments */}
                        {(() => {
                          // Parse attachments if it's a string, or use as is if it's already an array
                          let attachments = [];
                          if (msg.attachments) {
                            if (typeof msg.attachments === 'string') {
                              try {
                                attachments = JSON.parse(msg.attachments);
                              } catch (e) {
                                console.error('Failed to parse attachments:', e);
                                attachments = [];
                              }
                            } else if (Array.isArray(msg.attachments)) {
                              attachments = msg.attachments;
                            }
                          }
                          
                          if (attachments.length > 0) {
                            return (
                              <div className="mt-2 space-y-1">
                                {attachments.map((attachment: any, index: number) => (
                                  <div key={index} className="flex items-center space-x-2 p-2 bg-background/50 rounded border">
                                    {attachment.mime_type?.startsWith('image/') ? (
                                      <Image className="w-4 h-4 text-blue-500" />
                                    ) : (
                                      <FileText className="w-4 h-4 text-gray-500" />
                                    )}
                                    <span className="text-xs flex-1 truncate">{attachment.original_filename}</span>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-6 w-6 p-0"
                                      onClick={() => {
                                        const url = `/api/projects/${projectId}/chat/files/${attachment.filename}?token=${attachment.access_token}`;
                                        window.open(url, '_blank');
                                      }}
                                    >
                                      <Download className="w-3 h-3" />
                                    </Button>
                                  </div>
                                ))}
                              </div>
                            );
                          }
                          return null;
                        })()}
                      </div>
                    </div>
                  </div>
                ))}
                <div ref={messagesEndRef} />
              </CardContent>
              <div className="border-t border-border p-4">
                {/* File attachments preview */}
                {uploadedFiles.length > 0 && (
                  <div className="mb-3 p-2 bg-muted/50 rounded-lg">
                    <div className="text-xs text-muted-foreground mb-2">Attached files:</div>
                    <div className="space-y-1">
                      {uploadedFiles.map((file, index) => (
                        <div key={index} className="flex items-center space-x-2 p-1 bg-background rounded">
                          <File className="w-3 h-3 text-gray-500" />
                          <span className="text-xs flex-1 truncate">{file.filename}</span>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-4 w-4 p-0"
                            onClick={() => removeFile(index)}
                          >
                            <X className="w-3 h-3" />
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Mention suggestions */}
                {showMentionSuggestions && (
                  <div className="mb-2 p-2 bg-background border rounded-lg shadow-lg max-h-32 overflow-y-auto">
                    <div className="text-xs text-muted-foreground mb-1">Mention team member:</div>
                    {parsedTeamMembers
                      .filter(member => 
                        (member.user?.name || member.name || '')
                          .toLowerCase()
                          .includes(mentionQuery.toLowerCase())
                      )
                      .map((member, index) => (
                        <div
                          key={member.user_id}
                          className="flex items-center space-x-2 p-1 rounded hover:bg-muted cursor-pointer"
                          onClick={() => insertMention(member)}
                        >
                          <Avatar className="w-4 h-4">
                            <AvatarFallback className="text-xs">
                              {(member.user?.name || member.name || 'U')[0]}
                            </AvatarFallback>
                          </Avatar>
                          <span className="text-xs">{member.user?.name || member.name}</span>
                        </div>
                      ))}
                  </div>
                )}

                <form onSubmit={handleSendMessage} className="flex space-x-2">
                  <div className="flex-1 relative">
                    <Input
                      value={message}
                      onChange={handleMentionInput}
                      placeholder={isConnected ? "Type your message... Use @ to mention team members" : "Connecting..."}
                      className="flex-1"
                      maxLength={500}
                      disabled={isLoading || !isConnected}
                      onDragOver={handleDragOver}
                      onDragLeave={handleDragLeave}
                      onDrop={handleDrop}
                    />
                    {isDragOver && (
                      <div className="absolute inset-0 bg-blue-500/10 border-2 border-dashed border-blue-500 rounded flex items-center justify-center">
                        <span className="text-blue-600 font-medium">Drop files here</span>
                      </div>
                    )}
                  </div>
                  
                  <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    className="hidden"
                    onChange={(e) => e.target.files && handleFileUpload(e.target.files)}
                    accept=".jpg,.jpeg,.png,.gif,.pdf,.doc,.docx,.txt,.zip,.rar,.7z,.js,.ts,.py,.java,.cpp,.c,.html,.css,.json,.xml,.md,.log"
                  />
                  
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isUploading || !isConnected}
                    className="px-3"
                  >
                    <Paperclip className="w-4 h-4" />
                  </Button>
                  
                  <Button 
                    type="submit" 
                    size="sm" 
                    className="px-4" 
                    disabled={(!message.trim() && uploadedFiles.length === 0) || isLoading || !isConnected}
                  >
                    <Send className="w-4 h-4" />
                  </Button>
                </form>
                
                <div className="flex items-center justify-between mt-2">
                  <p className="text-xs text-muted-foreground">
                    {message.length}/500 characters
                    {uploadedFiles.length > 0 && ` • ${uploadedFiles.length} file(s) attached`}
                  </p>
                  {!isConnected && (
                    <p className="text-xs text-red-500 flex items-center">
                      <AlertCircle className="w-3 h-3 mr-1" />
                      Not connected
                    </p>
                  )}
                  {!canManage && (
                    <p className="text-xs text-muted-foreground flex items-center">
                      <Lock className="w-3 h-3 mr-1" />
                      Team management requires lead role
                    </p>
                  )}
                </div>
              </div>
            </>
          )}
        </Card>
      </div>

      <div className="space-y-6">
        <Card className="border-0 bg-background/50 backdrop-blur">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm">Team Members</CardTitle>
              {canManage && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setIsAddUserOpen(true);
                    fetchUsers();
                  }}
                >
                  <Plus className="w-4 h-4 mr-1" /> Add Member
                </Button>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {parsedTeamMembers.map(member => (
                <div key={member.user_id} className="flex items-center space-x-3">
                  <div className="relative">
                    <Avatar className="w-8 h-8">
                      <AvatarImage src={member.user?.avatar} />
                      <AvatarFallback>{member.user?.name?.[0] || 'U'}</AvatarFallback>
                    </Avatar>
                    <div className="absolute -bottom-0.5 -right-0.5 w-3 h-3 bg-green-500 border-2 border-background rounded-full" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium">{member.user?.name || 'Unknown User'}</p>
                    <p className="text-xs text-muted-foreground">
                      {member.role.replace('_', ' ')}
                    </p>
                  </div>
                </div>
              ))}
              {parsedTeamMembers.length === 0 && (
                <div className="text-center py-4 text-muted-foreground">
                  <p className="text-sm">No team members yet</p>
                  {canManage && (
                    <p className="text-xs mt-1">Click "Add Member" to invite users</p>
                  )}
                </div>
              )}
            </div>
          </CardContent>
        </Card>
        <Card className="border-0 bg-background/50 backdrop-blur">
          <CardHeader>
            <CardTitle className="text-sm">Chat Guidelines</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground space-y-2">
            <p>• Keep conversations project-focused</p>
            <p>• Use @mentions to notify team members</p>
            <p>• Share files by dragging and dropping</p>
            <p>• Project leads can access AI assistance</p>
            <p>• Team management requires lead permissions</p>
          </CardContent>
        </Card>
      </div>

      {roleInfo.isLead && (
        <AIAssistant open={isAIOpen} onOpenChange={setIsAIOpen} projectId={projectId} roleInfo={roleInfo} />
      )}

      {isAddUserOpen && (
        <div className="fixed inset-0 z-50 bg-black/30 backdrop-blur-sm flex items-center justify-center">
          <Card className="w-[400px]">
            <CardHeader>
              <CardTitle>Add Team Member</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <Input
                placeholder="Search by name or email"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full"
              />
              <div className="max-h-40 overflow-y-auto border rounded p-2">
                {filteredUsers.map(u => (
                  <div
                    key={u.id}
                    className={`p-2 rounded cursor-pointer hover:bg-accent ${selectedUserId === u.id ? 'bg-accent' : ''}`}
                    onClick={() => setSelectedUserId(u.id)}
                  >
                    <span className="font-medium">{u.name}</span> <span className="text-xs text-muted-foreground">({u.email})</span>
                  </div>
                ))}
              </div>
              <select
                className="w-full border rounded p-2"
                value={selectedRole}
                onChange={e => setSelectedRole(e.target.value)}
              >
                {ROLES.map(r => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
              <div className="flex justify-end space-x-2 mt-2">
                <Button variant="outline" onClick={() => setIsAddUserOpen(false)} disabled={isLoading}>
                  Cancel
                </Button>
                <Button onClick={handleAddUser} disabled={!selectedUserId || isLoading}>
                  {isLoading ? 'Inviting...' : 'Invite'}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

export default TeamChat;