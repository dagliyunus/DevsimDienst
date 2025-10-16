/**
 * TypeScript Type Definitions
 * 
 * This module contains all the TypeScript interfaces and type definitions
 * for the DevSimDienst project management application. It provides type
 * safety and IntelliSense support throughout the frontend codebase.
 * 
 * The types are designed to match the backend API responses and provide
 * consistent data structures across the application. They include proper
 * optional properties, union types, and nested object structures for
 * complex data relationships.
 */

// =============================================================================
// USER AND AUTHENTICATION TYPES
// =============================================================================

/**
 * User interface representing a system user
 * 
 * This interface defines the structure of user data throughout the application.
 * It includes both system-wide user information and optional project-specific
 * role information for context-aware displays.
 */
export interface User {
  id: string;                                                    // Unique user identifier
  email: string;                                                 // User's email address
  name: string;                                                  // User's display name
  role: 'owner' | 'team_lead' | 'project_manager' | 'member';   // System-wide user role
  avatar?: string;                                               // Optional profile picture URL
  project_role?: 'owner' | 'team_lead' | 'project_manager' | 'member'; // Project-specific role
}

/**
 * Authentication context type for React Context
 * 
 * This type defines the structure of the authentication context, including
 * user state, authentication token, and authentication methods. It's used
 * by the AuthProvider to provide authentication functionality to the app.
 */
export type AuthContextType = {
  user: User | null;                                             // Current authenticated user
  authToken: string | null;                                      // JWT authentication token
  login: (email: string, password: string) => Promise<void>;     // Login function
  register: (email: string, password: string, name: string) => Promise<void>; // Registration function
  logout: () => void;                                            // Logout function
  isLoading: boolean;                                            // Loading state for auth operations
};

// =============================================================================
// PROJECT MANAGEMENT TYPES
// =============================================================================

/**
 * Project interface representing a project in the system
 * 
 * This interface defines the structure of project data, including basic
 * information, status, ownership, team membership, and associated phases.
 * Projects are the top-level organizational units in the system.
 */
export interface Project {
  id: string;                                                    // Unique project identifier
  name: string;                                                  // Project name
  description: string;                                           // Project description
  status: 'planning' | 'active' | 'on_hold' | 'completed';      // Current project status
  createdAt: string;                                             // Project creation timestamp
  updatedAt: string;                                             // Last modification timestamp
  owner: User;                                                   // Project owner
  team?: User[];                                                 // Project team members
  isTeamProject: boolean;                                        // Whether this is a team project
  phases?: Phase[];                                              // Project phases
}

/**
 * Phase interface representing a project phase
 * 
 * Phases are major milestones or stages within a project. They can contain
 * subphases and tasks, providing organizational structure for project work.
 */
export interface Phase {
  id: string;                                                    // Unique phase identifier
  projectId: string;                                             // Parent project ID
  name: string;                                                  // Phase name
  description: string;                                           // Phase description
  order: number;                                                 // Display order within project
  status: 'pending' | 'active' | 'completed';                   // Current phase status
  startDate?: string;                                            // Phase start date
  endDate?: string;                                              // Phase end date
  subPhases?: SubPhase[];                                        // Child subphases
}

/**
 * SubPhase interface representing a subphase within a phase
 * 
 * Subphases provide additional granular organization within phases,
 * allowing for more detailed project planning and task organization.
 */
export interface SubPhase {
  id: string;                                                    // Unique subphase identifier
  phaseId: string;                                               // Parent phase ID
  name: string;                                                  // Subphase name
  description: string;                                           // Subphase description
  order: number;                                                 // Display order within phase
  status: 'pending' | 'active' | 'completed';                   // Current subphase status
}

// =============================================================================
// TASK MANAGEMENT TYPES
// =============================================================================

/**
 * Task interface representing a work item within a project
 * 
 * Tasks are the smallest unit of work tracking in the system. They can be
 * assigned to users and organized within phases and subphases. Tasks follow
 * a kanban-style workflow with different statuses and priority levels.
 */
export interface Task {
  id: string;                                                    // Unique task identifier
  projectId: string;                                             // Parent project ID
  phaseId?: string;                                              // Optional parent phase ID
  subPhaseId?: string;                                           // Optional parent subphase ID
  title: string;                                                 // Task title
  description: string;                                           // Task description
  status: 'todo' | 'in_progress' | 'review' | 'done';           // Current task status
  priority: 'low' | 'medium' | 'high' | 'urgent';               // Task priority level
  assignedTo?: User;                                             // User assigned to the task
  createdAt: string;                                             // Task creation timestamp
  updatedAt: string;                                             // Last modification timestamp
  dueDate?: string;                                              // Task deadline
}

// =============================================================================
// COMMUNICATION TYPES
// =============================================================================

/**
 * Chat message interface for project communication
 * 
 * This interface defines the structure of chat messages within project
 * conversations. Messages can include mentions, attachments, and different
 * types (user messages, system messages, AI responses).
 */
export interface ChatMessage {
  id: string;                                                    // Unique message identifier
  projectId: string;                                             // Project where message was sent
  userId: string;                                                // Message sender ID
  user: User;                                                    // Message sender information
  content: string;                                               // Message text content
  timestamp: string;                                             // Message timestamp
  type: 'message' | 'system' | 'ai_response';                   // Message type
  mentions?: string[];                                           // Array of mentioned user IDs
  attachments?: ChatAttachment[];                                // File attachments
}

/**
 * Chat attachment interface for file uploads in chat
 * 
 * This interface defines the structure of file attachments in chat messages,
 * including file metadata and access tokens for secure file retrieval.
 */
export interface ChatAttachment {
  id: string;                                                    // Unique attachment identifier
  filename: string;                                              // System-generated filename
  original_filename: string;                                     // Original filename
  file_size: number;                                             // File size in bytes
  mime_type: string;                                             // File MIME type
  access_token: string;                                          // Token for secure file access
}

// =============================================================================
// UTILITY TYPES
// =============================================================================

/**
 * User role types for better type safety
 * 
 * These type aliases provide semantic meaning and type safety for user roles
 * throughout the application. They ensure consistency between system-wide
 * and project-specific role assignments.
 */
export type UserRole = 'owner' | 'team_lead' | 'project_manager' | 'member';
export type ProjectRole = 'owner' | 'team_lead' | 'project_manager' | 'member';

/**
 * API error response type
 * 
 * This interface defines the structure of error responses from the backend API,
 * providing consistent error handling across the application.
 */
export interface ApiError {
  detail: string;                                                // Error message
  status_code?: number;                                          // HTTP status code
}

// =============================================================================
// TIME TRACKING TYPES
// =============================================================================

/**
 * Time entry interface for tracking time spent on tasks
 * 
 * This interface represents individual time tracking sessions where users
 * log time spent working on specific tasks, enabling productivity analysis
 * and billing capabilities.
 */
export interface TimeEntry {
  id: string;                                                    // Unique time entry identifier
  userId: string;                                                // User who logged the time
  taskId: string;                                                // Task being worked on
  projectId: string;                                             // Project context
  startTime: string;                                             // When work started
  endTime?: string;                                              // When work ended (null if ongoing)
  durationMinutes?: number;                                      // Calculated duration in minutes
  description?: string;                                          // Optional description of work done
  isBillable: boolean;                                           // Whether this time is billable
  hourlyRate?: number;                                           // Hourly rate for billing calculations
  createdAt: string;                                             // When entry was created
  updatedAt: string;                                             // Last modification time
  
  // Related data
  user?: User;                                                   // User who logged the time
  task?: Task;                                                   // Task being worked on
  project?: Project;                                             // Project context
}

/**
 * Time entry summary interface for reporting
 * 
 * This interface provides aggregated time tracking data for project
 * reporting and productivity analysis.
 */
export interface TimeEntrySummary {
  totalMinutes: number;                                          // Total time logged
  totalHours: number;                                            // Total time in hours
  billableMinutes: number;                                       // Total billable time
  billableHours: number;                                         // Total billable time in hours
  totalEntries: number;                                          // Number of time entries
  averageSessionLength: number;                                  // Average session length in minutes
  totalBillableAmount?: number;                                  // Total billable amount
}

// =============================================================================
// ANALYTICS TYPES
// =============================================================================

/**
 * Project analytics interface for comprehensive project insights
 * 
 * This interface provides detailed analytics data for project performance,
 * progress tracking, and decision-making insights.
 */
export interface ProjectAnalytics {
  projectId: string;                                             // Project identifier
  projectName: string;                                           // Project name
  
  // Task metrics
  totalTasks: number;                                            // Total number of tasks
  completedTasks: number;                                        // Number of completed tasks
  inProgressTasks: number;                                       // Number of tasks in progress
  pendingTasks: number;                                          // Number of pending tasks
  completionRate: number;                                        // Task completion percentage
  
  // Time metrics
  totalTimeLogged: number;                                       // Total time logged in minutes
  totalTimeLoggedHours: number;                                  // Total time logged in hours
  averageTaskDuration: number;                                   // Average time per task in minutes
  estimatedVsActualTime: number;                                 // Time estimation accuracy
  
  // Progress metrics
  overallProgress: number;                                       // Overall project progress percentage
  phaseProgress: Array<{                                         // Progress by phase
    phaseId: string;
    phaseName: string;
    totalTasks: number;
    completedTasks: number;
    progressRate: number;
  }>;
  weeklyVelocity: Array<{                                        // Weekly task completion velocity
    week: string;
    tasksCompleted: number;
    timeLogged: number;
  }>;
  
  // Team metrics
  activeTeamMembers: number;                                     // Number of active team members
  teamProductivity: number;                                      // Team productivity score
  memberContributions: Array<{                                   // Individual member contributions
    userId: string;
    userName: string;
    tasksAssigned: number;
    tasksCompleted: number;
    timeLoggedMinutes: number;
    contributionRate: number;
  }>;
  
  // Risk and quality metrics
  overdueTasks: number;                                          // Number of overdue tasks
  highPriorityTasks: number;                                     // Number of high priority tasks
  riskScore: number;                                             // Project risk assessment score
}

/**
 * Dashboard metrics interface for overview statistics
 * 
 * This interface provides high-level metrics for the main dashboard view.
 */
export interface DashboardMetrics {
  totalProjects: number;                                         // Total number of projects
  activeProjects: number;                                        // Number of active projects
  completedProjects: number;                                     // Number of completed projects
  totalTasks: number;                                            // Total number of tasks across all projects
  completedTasks: number;                                        // Total completed tasks
  totalTimeLogged: number;                                       // Total time logged across all projects
  teamMembers: number;                                           // Total team members
  recentActivity: Array<{                                        // Recent project activities
    type: string;
    taskId?: string;
    taskTitle?: string;
    projectId?: string;
    status?: string;
    updatedAt: string;
  }>;
}

/**
 * Productivity report interface for user performance analysis
 * 
 * This interface provides detailed productivity analytics for users and teams.
 */
export interface ProductivityReport {
  userId: string;                                                // User identifier
  userName: string;                                              // User name
  
  // Time tracking metrics
  totalTimeLogged: number;                                       // Total time logged in minutes
  billableTime: number;                                          // Billable time in minutes
  averageSessionLength: number;                                  // Average session length in minutes
  mostProductiveHours: number[];                                 // Most productive hours of the day
  
  // Task completion metrics
  tasksCompleted: number;                                        // Number of tasks completed
  tasksAssigned: number;                                         // Number of tasks assigned
  completionRate: number;                                        // Task completion rate
  averageTaskDuration: number;                                   // Average time per task
  
  // Project contributions
  projectsContributed: number;                                   // Number of projects contributed to
  projectContributions: Array<{                                  // Detailed project contributions
    projectId: string;
    projectName: string;
    tasksCompleted: number;
    timeLogged: number;
    contributionRate: number;
  }>;
  
  // Performance trends
  weeklyProductivity: Array<{                                    // Weekly productivity trends
    week: string;
    tasksCompleted: number;
    timeLogged: number;
    productivityScore: number;
  }>;
  monthlyProductivity: Array<{                                   // Monthly productivity trends
    month: string;
    tasksCompleted: number;
    timeLogged: number;
    productivityScore: number;
  }>;
}

// =============================================================================
// SMART TASK MANAGEMENT TYPES
// =============================================================================

/**
 * Smart prioritization result interface
 * 
 * This interface represents the results of AI-powered task prioritization
 * analysis, providing suggestions for optimal task ordering.
 */
export interface SmartPrioritizationResult {
  project_id: string;                                            // Project identifier
  prioritization_date: string;                                   // When prioritization was performed
  total_tasks: number;                                           // Total number of tasks analyzed
  prioritized_tasks: Array<{                                     // Prioritized task list
    task_id: string;
    task_title: string;
    current_priority: string;
    suggested_priority: string;
    priority_score: number;
    reasoning: string;
  }>;
}

/**
 * Auto scheduling result interface
 * 
 * This interface represents the results of automatic task scheduling
 * based on team capacity and dependencies.
 */
export interface AutoSchedulingResult {
  project_id: string;                                            // Project identifier
  scheduling_date: string;                                       // When scheduling was performed
  total_tasks_scheduled: number;                                 // Number of tasks scheduled
  scheduled_tasks: Array<{                                       // Scheduled task list
    task_id: string;
    task_title: string;
    suggested_assignee: string;
    suggested_assignee_name: string;
    estimated_hours: number;
    reasoning: string;
  }>;
}

// =============================================================================
// GLOBAL COLLABORATION TYPES
// =============================================================================