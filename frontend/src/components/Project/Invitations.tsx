import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { useToast } from '@/hooks/use-toast';
import { api } from '@/lib/api';
import { Check, X, Clock, User } from 'lucide-react';

interface Invitation {
  id: string;
  projectId: string;
  invitedUserId: string;
  invitedById: string;
  role: string;
  status: string;
  message?: string;
  createdAt: string;
  expiresAt: string;
  respondedAt?: string;
  project?: {
    id: string;
    name: string;
    description?: string;
  };
  invitedBy?: {
    id: string;
    name: string;
    email: string;
    avatar?: string;
    role: string;
  };
}

export function Invitations() {
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [loading, setLoading] = useState(true);
  const [responding, setResponding] = useState<string | null>(null);
  const { toast } = useToast();

  const fetchInvitations = async () => {
    try {
      const response = await api.getUserInvitations();
      setInvitations(response);
    } catch (error) {
      console.error('Failed to fetch invitations:', error);
      toast({
        title: 'Error',
        description: 'Failed to load invitations',
        variant: 'destructive',
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvitations();
  }, []);

  const handleRespond = async (invitationId: string, action: 'accept' | 'decline') => {
    setResponding(invitationId);
    try {
      await api.respondToInvitation(invitationId, action);
      
      toast({
        title: `Invitation ${action === 'accept' ? 'accepted' : 'declined'}`,
        description: action === 'accept' 
          ? 'You have been added to the project team.' 
          : 'You have declined the invitation.',
      });

      // Remove the invitation from the list
      setInvitations(prev => prev.filter(inv => inv.id !== invitationId));
    } catch (error) {
      console.error(`Failed to ${action} invitation:`, error);
      toast({
        title: 'Error',
        description: `Failed to ${action} invitation`,
        variant: 'destructive',
      });
    } finally {
      setResponding(null);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const isExpired = (expiresAt: string) => {
    return new Date(expiresAt) < new Date();
  };

  const getStatusBadge = (status: string, expiresAt: string) => {
    if (isExpired(expiresAt)) {
      return <Badge variant="secondary">Expired</Badge>;
    }
    
    switch (status) {
      case 'pending':
        return <Badge variant="default">Pending</Badge>;
      case 'accepted':
        return <Badge variant="default" className="bg-green-500">Accepted</Badge>;
      case 'declined':
        return <Badge variant="destructive">Declined</Badge>;
      default:
        return <Badge variant="secondary">{status}</Badge>;
    }
  };

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <User className="w-5 h-5" />
            Pending Invitations
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-4 text-muted-foreground">
            Loading invitations...
          </div>
        </CardContent>
      </Card>
    );
  }

  if (invitations.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <User className="w-5 h-5" />
            Pending Invitations
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-4 text-muted-foreground">
            <User className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p>No pending invitations</p>
            <p className="text-sm">You'll see project invitations here when they arrive</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <User className="w-5 h-5" />
          Pending Invitations ({invitations.length})
        </CardTitle>
        <CardDescription>
          Review and respond to project invitations
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {invitations.map((invitation) => (
          <div
            key={invitation.id}
            className="border rounded-lg p-4 space-y-3"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-start gap-3">
                <Avatar className="w-10 h-10">
                  <AvatarImage src={invitation.invitedBy?.avatar} />
                  <AvatarFallback>
                    {invitation.invitedBy?.name?.[0] || 'U'}
                  </AvatarFallback>
                </Avatar>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium">
                      {invitation.project?.name || 'Unknown Project'}
                    </h4>
                    {getStatusBadge(invitation.status, invitation.expiresAt)}
                  </div>
                  <p className="text-sm text-muted-foreground mb-2">
                    Invited by <span className="font-medium">{invitation.invitedBy?.name}</span> 
                    as <span className="font-medium">{invitation.role.replace('_', ' ')}</span>
                  </p>
                  {invitation.message && (
                    <p className="text-sm text-muted-foreground mb-2">
                      "{invitation.message}"
                    </p>
                  )}
                  <div className="flex items-center gap-4 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      Expires: {formatDate(invitation.expiresAt)}
                    </div>
                    {isExpired(invitation.expiresAt) && (
                      <Badge variant="destructive" className="text-xs">Expired</Badge>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {invitation.status === 'pending' && !isExpired(invitation.expiresAt) && (
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={() => handleRespond(invitation.id, 'accept')}
                  disabled={responding === invitation.id}
                  className="flex-1"
                >
                  <Check className="w-4 h-4 mr-1" />
                  Accept
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => handleRespond(invitation.id, 'decline')}
                  disabled={responding === invitation.id}
                  className="flex-1"
                >
                  <X className="w-4 h-4 mr-1" />
                  Decline
                </Button>
              </div>
            )}

            {responding === invitation.id && (
              <div className="text-center text-sm text-muted-foreground">
                Processing...
              </div>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
