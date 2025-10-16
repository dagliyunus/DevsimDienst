/**
 * API Utility Module
 * 
 * This module provides a centralized interface for all API communication
 * with the backend server. It includes error handling, authentication,
 * and a comprehensive set of API endpoints for the project management system.
 * 
 * The module uses a custom fetch wrapper that handles authentication tokens,
 * error responses, and provides consistent error handling across all API calls.
 * It also includes specific error handling for different HTTP status codes
 * and user-friendly error messages.
 */

import { toast } from '@/hooks/use-toast';
import { 
  TimeEntry, 
  TimeEntrySummary, 
  ProjectAnalytics, 
  DashboardMetrics, 
  SmartPrioritizationResult, 
  AutoSchedulingResult 
} from '@/types';

// =============================================================================
// API CONFIGURATION
// =============================================================================

/**
 * Base URL for the backend API server
 * 
 * This should be configured to match your backend server's address.
 * In production, this would typically be an environment variable.
 */
const API_BASE_URL = 'http://localhost:8000';

// =============================================================================
// ERROR HANDLING
// =============================================================================

/**
 * Handle API errors based on HTTP status codes
 * 
 * This function provides specific error handling for different HTTP status codes,
 * including authentication errors, permission issues, rate limiting, and server errors.
 * It returns user-friendly error messages and handles special cases like session
 * expiration and AI service unavailability.
 * 
 * @param response - The fetch Response object
 * @param data - The parsed response data
 * @returns string - User-friendly error message
 */
const handleApiError = (response: Response, data: any) => {
  switch (response.status) {
    case 401:
      // Session expired - trigger logout flow
      localStorage.removeItem('authToken');
      localStorage.removeItem('userData');
      window.location.href = '/login';
      return 'Session expired. Please log in again.';
    case 403:
      // Permission denied - provide specific error messages
      if (data.detail?.includes('lead role required')) {
        return 'This action requires lead permissions (owner, team lead, or project manager).';
      }
      if (data.detail?.includes('not a member')) {
        return 'You must be a member of this project to access this feature.';
      }
      return 'Access denied. You do not have permission to perform this action.';
    case 429:
      // Rate limiting
      return 'Rate limit exceeded. Please try again in a minute.';
    case 500:
      // Server errors with specific handling for AI services
      if (data.detail?.includes('AI service not configured')) {
        return 'AI service is currently unavailable. Please try again later.';
      }
      return 'Server error. Please try again later.';
    default:
      return data.detail || 'An unexpected error occurred.';
  }
};

// =============================================================================
// CENTRALIZED FETCH WRAPPER
// =============================================================================

/**
 * Centralized fetch wrapper for API calls
 * 
 * This function provides a consistent interface for all API calls with
 * automatic authentication token handling, error processing, and user
 * feedback through toast notifications.
 * 
 * @param endpoint - API endpoint path (without base URL)
 * @param options - Fetch options (method, body, headers, etc.)
 * @returns Promise<any> - Parsed response data
 * @throws Error - User-friendly error message
 */
export const apiFetch = async (
  endpoint: string,
  options: RequestInit = {}
): Promise<any> => {
  // Get authentication token from localStorage
  const authToken = localStorage.getItem('authToken');
  
  // Prepare request configuration with authentication
  const config: RequestInit = {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(authToken && { Authorization: `Bearer ${authToken}` }),
      ...options.headers,
    },
  };

  try {
    // Make the API request
    const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
    const data = await response.json();

    // Handle error responses
    if (!response.ok) {
      const errorMessage = handleApiError(response, data);
      
      // Show toast notifications for specific error types
      if (response.status === 429) {
        toast({
          title: "Rate limit exceeded",
          description: "Please wait a minute before trying again.",
          variant: "destructive",
        });
      } else if (response.status === 403) {
        toast({
          title: "Access denied",
          description: errorMessage,
          variant: "destructive",
        });
      } else if (response.status === 500) {
        toast({
          title: "Service unavailable",
          description: errorMessage,
          variant: "destructive",
        });
      }
      
      throw new Error(errorMessage);
    }

    return data;
  } catch (error) {
    // Handle network errors and other exceptions
    if (error instanceof Error) {
      throw error;
    }
    throw new Error('Network error. Please check your connection and try again.');
  }
};

// =============================================================================
// API ENDPOINTS
// =============================================================================

/**
 * API endpoints object containing all available API methods
 * 
 * This object provides a clean interface for all API operations,
 * organized by functionality (auth, projects, team, etc.).
 * Each method uses the centralized apiFetch function for consistent
 * error handling and authentication.
 */
export const api = {
  // ===========================================================================
  // AUTHENTICATION ENDPOINTS
  // ===========================================================================
  
  /**
   * Authenticate user and get access token
   * 
   * @param email - User's email address
   * @param password - User's password
   * @returns Promise<Response> - Raw fetch response for token handling
   */
  login: (email: string, password: string) => 
    fetch(`${API_BASE_URL}/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ username: email, password }),
    }),
  
  /**
   * Register a new user account
   * 
   * @param userData - User registration data
   * @returns Promise<any> - Created user information
   */
  register: (userData: { email: string; name: string; password: string; role: string }) =>
    apiFetch('/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    }),

  // ===========================================================================
  // PROJECT MANAGEMENT ENDPOINTS
  // ===========================================================================
  
  /**
   * Get all projects for the current user
   * 
   * @returns Promise<any> - List of user's projects
   */
  getProjects: () => apiFetch('/projects'),
  
  /**
   * Get a specific project by ID
   * 
   * @param id - Project ID
   * @returns Promise<any> - Project details
   */
  getProject: (id: string) => apiFetch(`/projects/${id}`),
  
  /**
   * Create a new project
   * 
   * @param projectData - Project creation data
   * @returns Promise<any> - Created project details
   */
  createProject: (projectData: any) => {
    console.log('🔍 API DEBUG - createProject called with:', projectData);
    console.log('🔍 API DEBUG - phases in projectData:', projectData.phases);
    return apiFetch('/projects', {
      method: 'POST',
      body: JSON.stringify(projectData),
    });
  },

  /**
   * Delete a project
   * 
   * @param id - Project ID to delete
   * @returns Promise<any> - Deletion result
   */
  deleteProject: (id: string) => apiFetch(`/projects/${id}`, {
    method: 'DELETE',
  }),

  // ===========================================================================
  // TEAM MANAGEMENT ENDPOINTS
  // ===========================================================================
  
  /**
   * Get team members for a project
   * 
   * @param projectId - Project ID
   * @returns Promise<any> - List of team members
   */
  getTeam: (projectId: string) => apiFetch(`/projects/${projectId}/team`),
  
  /**
   * Invite a user to join the project team
   * 
   * @param projectId - Project ID
   * @param userData - User invitation data
   * @returns Promise<any> - Invitation result
   */
  inviteUser: (projectId: string, userData: { user_id: string; role: string }) =>
    apiFetch(`/projects/${projectId}/team/invite`, {
      method: 'POST',
      body: JSON.stringify(userData),
    }),

  // ===========================================================================
  // INVITATION MANAGEMENT ENDPOINTS
  // ===========================================================================
  
  /**
   * Create a project invitation
   * 
   * @param projectId - Project ID
   * @param invitationData - Invitation details
   * @returns Promise<any> - Created invitation
   */
  createInvitation: (projectId: string, invitationData: { invited_user_id: string; role: string; message?: string }) =>
    apiFetch(`/projects/${projectId}/invitations`, {
      method: 'POST',
      body: JSON.stringify(invitationData),
    }),

  /**
   * Get all invitations for the current user
   * 
   * @returns Promise<any> - List of user's invitations
   */
  getUserInvitations: () => apiFetch('/invitations'),

  /**
   * Respond to an invitation (accept/decline)
   * 
   * @param invitationId - Invitation ID
   * @param action - Response action ('accept' or 'decline')
   * @returns Promise<any> - Response result
   */
  respondToInvitation: (invitationId: string, action: 'accept' | 'decline') =>
    apiFetch(`/invitations/${invitationId}/respond`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    }),

  /**
   * Get all invitations for a specific project
   * 
   * @param projectId - Project ID
   * @returns Promise<any> - List of project invitations
   */
  getProjectInvitations: (projectId: string) => apiFetch(`/projects/${projectId}/invitations`),

  /**
   * Get project team members
   * 
   * @param projectId - Project ID
   * @returns Promise<any> - List of team members
   */
  getProjectTeam: (projectId: string) => apiFetch(`/projects/${projectId}/team`),

  /**
   * Update a team member's role
   * 
   * @param projectId - Project ID
   * @param userId - User ID
   * @param role - New role
   * @returns Promise<any> - Update result
   */
  updateTeamMemberRole: (projectId: string, userId: string, role: string) =>
    apiFetch(`/projects/${projectId}/team/${userId}/role`, {
      method: 'PUT',
      body: JSON.stringify({ role }),
    }),

  /**
   * Remove a team member from the project
   * 
   * @param projectId - Project ID
   * @param userId - User ID to remove
   * @returns Promise<any> - Removal result
   */
  removeTeamMember: (projectId: string, userId: string) =>
    apiFetch(`/projects/${projectId}/team/${userId}`, {
      method: 'DELETE',
    }),

  // ===========================================================================
  // AI SCAFFOLDING ENDPOINTS
  // ===========================================================================
  
  /**
   * Start a new AI scaffolding session
   * 
   * @param data - Session initialization data
   * @returns Promise<any> - Session details
   */
  startScaffoldingSession: (data: { project_name: string }) =>
    apiFetch('/ai/scaffolding/start', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /**
   * Process an answer in the AI scaffolding session
   * 
   * @param sessionId - Session ID
   * @param data - User's answer
   * @returns Promise<any> - Processing result
   */
  processScaffoldingAnswer: (sessionId: string, data: { answer: any }) =>
    apiFetch(`/ai/scaffolding/${sessionId}/answer`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /**
   * Get AI scaffolding session details
   * 
   * @param sessionId - Session ID
   * @returns Promise<any> - Session details
   */
  getScaffoldingSession: (sessionId: string) =>
    apiFetch(`/ai/scaffolding/${sessionId}`),

  /**
   * Generate project information using AI
   * 
   * @param userInput - User's project description
   * @returns Promise<any> - Generated project information
   */
  generateProjectInfo: (userInput: string) =>
    apiFetch('/ai/generate-project-info', {
      method: 'POST',
      body: JSON.stringify({ user_input: userInput }),
    }),

  // ===========================================================================
  // NOTIFICATION ENDPOINTS
  // ===========================================================================
  
  /**
   * Get user's notifications with pagination
   * 
   * @param limit - Number of notifications to return
   * @param offset - Number of notifications to skip
   * @returns Promise<any> - List of notifications
   */
  getNotifications: (limit?: number, offset?: number) => {
    const params = new URLSearchParams();
    if (limit) params.append('limit', limit.toString());
    if (offset) params.append('offset', offset.toString());
    return apiFetch(`/notifications?${params.toString()}`);
  },

  /**
   * Get count of unread notifications
   * 
   * @returns Promise<any> - Unread notification count
   */
  getUnreadNotificationsCount: () => apiFetch('/notifications/unread-count'),

  /**
   * Mark a specific notification as read
   * 
   * @param notificationId - Notification ID
   * @returns Promise<any> - Update result
   */
  markNotificationRead: (notificationId: string) =>
    apiFetch(`/notifications/${notificationId}/mark-read`, {
      method: 'POST',
    }),

  /**
   * Mark all notifications as read
   * 
   * @returns Promise<any> - Update result
   */
  markAllNotificationsRead: () =>
    apiFetch('/notifications/mark-all-read', {
      method: 'POST',
    }),

  /**
   * Get user's notification settings
   * 
   * @returns Promise<any> - Notification settings
   */
  getNotificationSettings: () => apiFetch('/notification-settings'),

  /**
   * Update user's notification settings
   * 
   * @param settings - Updated notification settings
   * @returns Promise<any> - Update result
   */
  updateNotificationSettings: (settings: {
    email_notifications: boolean;
    task_assignments: boolean;
    project_updates: boolean;
  }) =>
    apiFetch('/notification-settings', {
      method: 'PUT',
      body: JSON.stringify(settings),
    }),

  // ===========================================================================
  // CHAT ENDPOINTS
  // ===========================================================================
  
  /**
   * Get chat messages for a project
   * 
   * @param projectId - Project ID
   * @returns Promise<any> - List of chat messages
   */
  getMessages: (projectId: string) =>
    apiFetch(`/projects/${projectId}/chat/messages`),
  
  /**
   * Send a chat message
   * 
   * @param projectId - Project ID
   * @param content - Message content
   * @param attachments - Optional file attachments
   * @returns Promise<any> - Sent message details
   */
  sendMessage: (projectId: string, content: string, attachments?: string[]) =>
    apiFetch(`/projects/${projectId}/chat/messages`, {
      method: 'POST',
      body: JSON.stringify({ content, attachments }),
    }),
  
  /**
   * Upload a file for chat attachment
   * 
   * @param projectId - Project ID
   * @param formData - File upload data
   * @returns Promise<any> - Upload result
   */
  uploadChatFile: (projectId: string, formData: FormData) =>
    fetch(`${API_BASE_URL}/projects/${projectId}/chat/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('authToken')}`,
      },
      body: formData,
    }).then(response => {
      if (!response.ok) {
        return response.json().then(data => {
          throw new Error(data.detail || 'Upload failed');
        });
      }
      return response.json();
    }),

  // ===========================================================================
  // AI ASSISTANT ENDPOINTS
  // ===========================================================================
  
  /**
   * Send a message to the AI assistant
   * 
   * @param projectId - Project ID
   * @param message - User's message
   * @returns Promise<any> - AI assistant response
   */
  aiAssistant: (projectId: string, message: string) =>
    apiFetch('/api/ai/assistant', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, message }),
    }),

  // ===========================================================================
  // USER MANAGEMENT ENDPOINTS
  // ===========================================================================
  
  /**
   * Get all users in the system
   * 
   * @returns Promise<any> - List of users
   */
  getUsers: () => apiFetch('/users'),
  
  /**
   * Search for users by name or email
   * 
   * @param query - Search query
   * @returns Promise<any> - List of matching users
   */
  searchUsers: (query: string) => apiFetch(`/users/search?query=${encodeURIComponent(query)}`),
  
  /**
   * Add a user to the project team
   * 
   * @param projectId - Project ID
   * @param userData - User data and role
   * @returns Promise<any> - Addition result
   */
  addUserToTeam: (projectId: string, userData: { user_id: string; role: string }) =>
    apiFetch(`/projects/${projectId}/team`, {
      method: 'POST',
      body: JSON.stringify(userData),
    }),

  // ===========================================================================
  // TASK MANAGEMENT ENDPOINTS
  // ===========================================================================
  
  /**
   * Create a new task
   * 
   * @param projectId - Project ID
   * @param taskData - Task creation data
   * @returns Promise<any> - Created task details
   */
  createTask: (projectId: string, taskData: any) =>
    apiFetch(`/projects/${projectId}/tasks`, {
      method: 'POST',
      body: JSON.stringify(taskData),
    }),

  /**
   * Update an existing task
   * 
   * @param projectId - Project ID
   * @param taskId - Task ID
   * @param taskData - Updated task data
   * @returns Promise<any> - Updated task details
   */
  updateTask: (projectId: string, taskId: string, taskData: any) =>
    apiFetch(`/projects/${projectId}/tasks/${taskId}`, {
      method: 'PUT',
      body: JSON.stringify(taskData),
    }),

  /**
   * Delete a task
   * 
   * @param projectId - Project ID
   * @param taskId - Task ID
   * @returns Promise<any> - Deletion result
   */
  deleteTask: (projectId: string, taskId: string) =>
    apiFetch(`/projects/${projectId}/tasks/${taskId}`, {
      method: 'DELETE',
    }),

  // =============================================================================
  // TIME TRACKING API METHODS
  // =============================================================================

  /**
   * Create a new time entry for a task
   */
  createTimeEntry: (projectId: string, taskId: string, timeEntry: {
    startTime: string;
    endTime?: string;
    description?: string;
    isBillable?: boolean;
    hourlyRate?: number;
  }) =>
    apiFetch(`/projects/${projectId}/tasks/${taskId}/time-entries`, {
      method: 'POST',
      body: JSON.stringify(timeEntry),
    }),

  /**
   * Get all time entries for a project
   */
  getProjectTimeEntries: (projectId: string) =>
    apiFetch(`/projects/${projectId}/time-entries`),

  /**
   * Get all time entries for a specific task
   */
  getTaskTimeEntries: (taskId: string) =>
    apiFetch(`/tasks/${taskId}/time-entries`),

  /**
   * Update an existing time entry
   */
  updateTimeEntry: (entryId: string, updates: {
    endTime?: string;
    description?: string;
    isBillable?: boolean;
    hourlyRate?: number;
    durationSeconds?: number;
    durationMinutes?: number;
  }) =>
    apiFetch(`/time-entries/${entryId}`, {
      method: 'PUT',
      body: JSON.stringify(updates),
    }),

  /**
   * Delete a time entry
   */
  deleteTimeEntry: (entryId: string) =>
    apiFetch(`/time-entries/${entryId}`, {
      method: 'DELETE',
    }),

  /**
   * Get time tracking summary for a project
   */
  getProjectTimeSummary: (projectId: string) =>
    apiFetch(`/projects/${projectId}/time-summary`),

  // =============================================================================
  // ANALYTICS API METHODS
  // =============================================================================

  /**
   * Get comprehensive analytics for a project
   */
  getProjectAnalytics: (projectId: string) =>
    apiFetch(`/projects/${projectId}/analytics`),

  /**
   * Get dashboard overview metrics
   */
  getDashboardMetrics: () =>
    apiFetch('/dashboard/metrics'),

  // =============================================================================
  // SMART TASK MANAGEMENT API METHODS
  // =============================================================================

  /**
   * Run AI-powered smart prioritization
   */
  getSmartPrioritization: (projectId: string) =>
    apiFetch(`/projects/${projectId}/tasks/smart-prioritization`, {
      method: 'POST',
    }),

  /**
   * Run automatic task scheduling
   */
  getAutoScheduling: (projectId: string) =>
    apiFetch(`/projects/${projectId}/tasks/auto-schedule`, {
      method: 'POST',
    }),
};

// =============================================================================
// GLOBAL COLLABORATION API METHODS
// =============================================================================
