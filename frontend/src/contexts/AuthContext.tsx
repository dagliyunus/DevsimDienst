/**
 * Authentication Context Provider
 * 
 * This module provides global authentication state management for the
 * DevSimDienst project management application. It handles user login,
 * registration, logout, and session persistence using React Context API.
 * 
 * The context provides authentication state (user, token, loading) and
 * authentication methods (login, register, logout) to all child components.
 * It also handles automatic session restoration from localStorage on app startup.
 */

import React, { createContext, useContext, useState, useEffect } from 'react';
import { User, AuthContextType } from '@/types';
import { toast } from '@/hooks/use-toast';
import { api } from '@/lib/api';

/**
 * Authentication Context
 * 
 * This context provides authentication state and methods to all components
 * in the application. It uses TypeScript for type safety and includes
 * proper error handling for context usage outside of the provider.
 */
const AuthContext = createContext<AuthContextType | undefined>(undefined);

/**
 * Custom hook for accessing authentication context
 * 
 * This hook provides a safe way to access the authentication context
 * from any component. It includes error handling for cases where the
 * hook is used outside of the AuthProvider.
 * 
 * @returns AuthContextType - Authentication context with user state and methods
 * @throws Error - If used outside of AuthProvider
 */
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

/**
 * Authentication Provider Component
 * 
 * This component wraps the application and provides authentication state
 * and methods to all child components. It manages user sessions, handles
 * login/logout operations, and persists authentication state in localStorage.
 * 
 * The provider automatically restores user sessions from localStorage on
 * application startup, providing seamless user experience across browser
 * sessions.
 * 
 * @param children - React components that will have access to auth context
 * @returns JSX.Element - Provider component with authentication context
 */
export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Authentication state
  const [user, setUser] = useState<User | null>(null);           // Current user data
  const [authToken, setAuthToken] = useState<string | null>(null); // JWT authentication token
  const [isLoading, setIsLoading] = useState(true);             // Loading state for auth operations

  /**
   * Initialize authentication state from localStorage
   * 
   * This effect runs on component mount to restore user sessions
   * from localStorage. It handles token and user data validation,
   * and cleans up invalid data if parsing fails.
   */
  useEffect(() => {
    // Retrieve stored authentication data
    const token = localStorage.getItem('authToken');
    const userData = localStorage.getItem('userData');

    if (token && userData) {
      try {
        // Parse and validate stored user data
        setUser(JSON.parse(userData));
        setAuthToken(token);
      } catch (error) {
        // Clean up invalid data if parsing fails
        console.error('Error parsing user data:', error);
        localStorage.removeItem('authToken');
        localStorage.removeItem('userData');
      }
    }
    setIsLoading(false);
  }, []);

  /**
   * Authenticate user with email and password
   * 
   * This function handles user login by sending credentials to the API,
   * storing the authentication token and user data, and updating the
   * application state. It includes proper error handling and user feedback.
   * 
   * @param email - User's email address
   * @param password - User's password
   * @returns Promise<void> - Resolves when login is complete
   * @throws Error - If login fails
   */
  const login = async (email: string, password: string) => {
    setIsLoading(true);
    try {
      // Send login request to API
      const response = await api.login(email, password);
      const data = await response.json();
      
      // Handle API errors
      if (!response.ok) {
        throw new Error(data.detail || 'Login failed');
      }

      // Store authentication data in localStorage and state
      localStorage.setItem('authToken', data.access_token);
      localStorage.setItem('userData', JSON.stringify(data.user));
      setUser(data.user);
      setAuthToken(data.access_token);

      // Show success notification
      toast({
        title: "Welcome back!",
        description: "You have successfully logged in.",
      });
    } catch (error) {
      // Show error notification
      toast({
        title: "Login failed",
        description: "Please check your credentials and try again.",
        variant: "destructive",
      });
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Register a new user account
   * 
   * This function handles user registration by sending user data to the API,
   * creating a new account, and automatically logging the user in. It includes
   * proper error handling and user feedback.
   * 
   * @param email - User's email address
   * @param password - User's password
   * @param name - User's display name
   * @returns Promise<void> - Resolves when registration is complete
   * @throws Error - If registration fails
   */
  const register = async (email: string, password: string, name: string) => {
    setIsLoading(true);
    try {
      // Send registration request to API
      const data = await api.register({
        email,
        name,
        password,
        role: 'team_lead', // Default role for new users
      });

      // Store authentication data (handle both real and mock tokens)
      localStorage.setItem('authToken', data.access_token || 'mock-jwt-token');
      localStorage.setItem('userData', JSON.stringify(data));
      setUser(data);
      setAuthToken(data.access_token || 'mock-jwt-token');

      // Show success notification
      toast({
        title: "Welcome to DevSimDienst!",
        description: "Your account has been created successfully.",
      });
    } catch (error) {
      // Show error notification
      toast({
        title: "Registration failed",
        description: "Please try again.",
        variant: "destructive",
      });
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Log out the current user
   * 
   * This function clears the user's authentication state by removing
   * stored data from localStorage and resetting the application state.
   * It provides user feedback through a toast notification.
   */
  const logout = () => {
    // Clear stored authentication data
    localStorage.removeItem('authToken');
    localStorage.removeItem('userData');
    
    // Reset application state
    setUser(null);
    setAuthToken(null);
    
    // Show logout notification
    toast({
      title: "Logged out",
      description: "You have been successfully logged out.",
    });
  };

  /**
   * Provide authentication context to child components
   * 
   * The context value includes all authentication state and methods
   * that child components can access through the useAuth hook.
   */
  return (
    <AuthContext.Provider value={{ user, authToken, login, register, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};