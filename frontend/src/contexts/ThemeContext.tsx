/**
 * Theme Context Provider
 * 
 * This module provides global theme management for the DevSimDienst project
 * management application. It handles dark/light mode switching, theme
 * persistence in localStorage, and automatic theme detection based on
 * system preferences.
 * 
 * The context provides theme state and toggle functionality to all child
 * components, enabling consistent theming across the entire application.
 */

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

/**
 * Available theme options
 * 
 * The application supports two theme modes: light and dark.
 * These themes are applied using CSS classes and Tailwind CSS utilities.
 */
type Theme = 'light' | 'dark';

/**
 * Theme context interface
 * 
 * Defines the structure of the theme context, including the current
 * theme state and the function to toggle between themes.
 */
interface ThemeContextType {
  theme: Theme;           // Current theme ('light' or 'dark')
  toggleTheme: () => void; // Function to switch between themes
}

/**
 * Theme Context
 * 
 * This context provides theme state and methods to all components
 * in the application. It uses TypeScript for type safety and includes
 * proper error handling for context usage outside of the provider.
 */
const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

/**
 * Custom hook for accessing theme context
 * 
 * This hook provides a safe way to access the theme context from any
 * component. It includes error handling for cases where the hook is
 * used outside of the ThemeProvider.
 * 
 * @returns ThemeContextType - Theme context with current theme and toggle function
 * @throws Error - If used outside of ThemeProvider
 */
export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};

/**
 * Theme Provider Props Interface
 * 
 * Defines the props for the ThemeProvider component, which accepts
 * React children components.
 */
interface ThemeProviderProps {
  children: ReactNode;
}

/**
 * Theme Provider Component
 * 
 * This component wraps the application and provides theme state and
 * methods to all child components. It manages theme switching, persists
 * theme preferences in localStorage, and automatically detects system
 * theme preferences on first load.
 * 
 * The provider automatically applies the selected theme to the document
 * root element using CSS classes, enabling Tailwind CSS dark mode
 * functionality throughout the application.
 * 
 * @param children - React components that will have access to theme context
 * @returns JSX.Element - Provider component with theme context
 */
export const ThemeProvider: React.FC<ThemeProviderProps> = ({ children }) => {
  // Theme state - defaults to 'light' theme
  const [theme, setTheme] = useState<Theme>('light');

  /**
   * Initialize theme from localStorage or system preferences
   * 
   * This effect runs on component mount to restore the user's theme
   * preference. It first checks localStorage for a saved preference,
   * then falls back to system theme preference if no saved preference
   * exists.
   */
  useEffect(() => {
    // Try to get saved theme from localStorage
    const savedTheme = localStorage.getItem('theme') as Theme;
    
    if (savedTheme) {
      // Use saved theme preference
      setTheme(savedTheme);
    } else if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
      // Fall back to system dark mode preference
      setTheme('dark');
    }
    // If neither exists, keep the default 'light' theme
  }, []);

  /**
   * Apply theme to document and persist in localStorage
   * 
   * This effect runs whenever the theme state changes. It applies
   * the theme to the document root element using CSS classes and
   * saves the preference to localStorage for persistence across
   * browser sessions.
   */
  useEffect(() => {
    // Toggle 'dark' class on document root element
    // This enables Tailwind CSS dark mode utilities
    document.documentElement.classList.toggle('dark', theme === 'dark');
    
    // Save theme preference to localStorage
    localStorage.setItem('theme', theme);
  }, [theme]);

  /**
   * Toggle between light and dark themes
   * 
   * This function switches the current theme between 'light' and 'dark'.
   * It's used by theme toggle buttons and other UI elements that need
   * to change the application theme.
   */
  const toggleTheme = () => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light');
  };

  /**
   * Provide theme context to child components
   * 
   * The context value includes the current theme state and the toggle
   * function that child components can access through the useTheme hook.
   */
  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
};
