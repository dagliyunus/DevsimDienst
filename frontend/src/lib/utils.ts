import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

// Role checking utilities for backend security alignment
export const isLeadRole = (role: string | null | undefined): boolean => {
  if (!role) return false;
  const normalizedRole = role.toLowerCase().replace(/\s+/g, '_');
  return ['owner', 'team_lead', 'project_manager'].includes(normalizedRole);
};

export const isMember = (role: string | null | undefined): boolean => {
  return role !== null && role !== undefined;
};

export const getProjectRole = (member: any): string | null => {
  // Handle different possible field names from backend
  const role = member.project_role || member.projectRole || member.role_in_project || member.role || null;
  
  // Normalize role names for consistency
  if (!role) return null;
  
  const roleMap: { [key: string]: string } = {
    'team_lead': 'team_lead',
    'team-lead': 'team_lead',
    'teamlead': 'team_lead',
    'project_manager': 'project_manager',
    'project-manager': 'project_manager',
    'projectmanager': 'project_manager',
    'member': 'member',
    'owner': 'owner'
  };
  
  const normalizedRole = role.toLowerCase().replace(/\s+/g, '_');
  return roleMap[normalizedRole] || role;
};

export const getUserRole = (member: any): string => {
  return member.role || member.user_role || 'member';
};

// Enhanced role utilities for project-scoped permissions
export interface ProjectRoleInfo {
  isMember: boolean;
  isLead: boolean;
  role: string | null;
  isLoading: boolean;
  error: string | null;
}

export const useProjectRole = (
  teamMembers: any[],
  currentUserId: string | null,
  isLoading: boolean = false,
  error: string | null = null
): ProjectRoleInfo => {
  if (!currentUserId) {
    return {
      isMember: false,
      isLead: false,
      role: null,
      isLoading: false,
      error: 'User not authenticated'
    };
  }

  if (isLoading) {
    return {
      isMember: false,
      isLead: false,
      role: null,
      isLoading: true,
      error: null
    };
  }

  if (error) {
    return {
      isMember: false,
      isLead: false,
      role: null,
      isLoading: false,
      error
    };
  }

  const currentUserMember = teamMembers.find(member => {
    // Handle different possible member structures
    const memberId = member.id || member.user_id || member.user?.id;
    return memberId === currentUserId;
  });
  
  const role = currentUserMember ? getProjectRole(currentUserMember) : null;

  return {
    isMember: isMember(role),
    isLead: isLeadRole(role),
    role,
    isLoading: false,
    error: null
  };
};

// Team member parsing for new response shape
export interface TeamMember {
  user_id: string;
  role: string;
  user: {
    id: string;
    name: string;
    email: string;
    avatar?: string;
  };
}

export const parseTeamMembers = (teamData: any[]): TeamMember[] => {
  return teamData.map(member => {
    // Handle different possible data structures
    const userId = member.user_id || member.id;
    const role = getProjectRole(member); // Use the normalized role function
    const user = member.user || member;
    
    return {
      user_id: userId,
      role: role || 'member',
      user: {
        id: user.id || userId,
        name: user.name || 'Unknown User',
        email: user.email || '',
        avatar: user.avatar,
      }
    };
  });
};

// Error handling utilities
export const handleApiError = (response: Response, data: any) => {
  switch (response.status) {
    case 403:
      if (data.detail?.includes('lead role required')) {
        return 'This action requires lead permissions (owner, team lead, or project manager).';
      }
      if (data.detail?.includes('not a member')) {
        return 'You must be a member of this project to access this feature.';
      }
      return 'Access denied. You do not have permission to perform this action.';
    case 429:
      return 'Rate limit exceeded. Please try again in a minute.';
    case 500:
      if (data.detail?.includes('AI service not configured')) {
        return 'AI service is currently unavailable. Please try again later.';
      }
      return 'Server error. Please try again later.';
    default:
      return data.detail || 'An unexpected error occurred.';
  }
};

// Input validation utilities
export const validateProjectName = (name: string): string | null => {
  if (!name.trim()) return 'Project name is required.';
  if (name.length > 100) return 'Project name must be 100 characters or less.';
  return null;
};

export const validateDescription = (description: string): string | null => {
  if (description.length > 500) return 'Description must be 500 characters or less.';
  return null;
};

export const validateAIMessage = (message: string): string | null => {
  if (!message.trim()) return 'Message is required.';
  if (message.length > 500) return 'Message must be 500 characters or less.';
  return null;
};

// Permission checking utilities
export const canAccessAI = (roleInfo: ProjectRoleInfo): boolean => {
  return roleInfo.isLead && !roleInfo.isLoading && !roleInfo.error;
};

export const canManageTeam = (roleInfo: ProjectRoleInfo): boolean => {
  return roleInfo.isLead && !roleInfo.isLoading && !roleInfo.error;
};

export const canAccessChat = (roleInfo: ProjectRoleInfo): boolean => {
  return roleInfo.isMember && !roleInfo.isLoading && !roleInfo.error;
};

// UI state utilities
export const shouldShowGatedContent = (roleInfo: ProjectRoleInfo): boolean => {
  return !roleInfo.isLoading && !roleInfo.error;
};

export const getPermissionMessage = (roleInfo: ProjectRoleInfo, feature: 'ai' | 'team' | 'chat'): string => {
  if (roleInfo.isLoading) return 'Loading permissions...';
  if (roleInfo.error) return 'Unable to load permissions.';
  
  switch (feature) {
    case 'ai':
      return roleInfo.isLead ? '' : 'AI Assistant is only available to project leads.';
    case 'team':
      return roleInfo.isLead ? '' : 'Team management requires lead permissions.';
    case 'chat':
      return roleInfo.isMember ? '' : 'You must be a member of this project to access chat.';
    default:
      return '';
  }
};
