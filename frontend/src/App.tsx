
/**
 * Main Application Component
 * 
 * This is the root component of the DevSimDienst project management application.
 * It sets up the application's providers, routing, and overall structure.
 * The component uses React Query for data fetching, React Router for navigation,
 * and various UI providers for theming, authentication, and notifications.
 * 
 * The application follows a provider pattern where context providers wrap
 * the entire application to provide global state and functionality to all
 * child components.
 */

// UI Component imports for global providers and notifications
import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";

// Internationalization
import { useTranslation } from "react-i18next";

// Data fetching and state management imports
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

// Routing imports
import { BrowserRouter, Routes, Route } from "react-router-dom";

// Context providers for global state management
import { AuthProvider } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";

// Layout and page component imports
import Layout from "@/components/Layout/Layout";
import Landing from "@/pages/Landing";
import Features from "@/pages/Features";
import Pricing from "@/pages/Pricing";
import About from "@/pages/About";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import Dashboard from "@/pages/Dashboard";
import ProjectDetail from "@/pages/ProjectDetail";
import NotFound from "@/pages/NotFound";

// React imports
import React from "react";

// Authentication and route protection
import ProtectedRoute from "@/components/ProtectedRoute";

/**
 * React Query client instance for data fetching and caching
 * 
 * This client manages server state, caching, background updates,
 * and synchronization across the application. It provides a powerful
 * data fetching solution with automatic caching and background updates.
 */
const queryClient = new QueryClient();

/**
 * Main App Component
 * 
 * This component serves as the application's entry point and sets up
 * all necessary providers and routing configuration. It follows a
 * hierarchical provider pattern where each provider wraps the components
 * that need access to its functionality.
 * 
 * Provider Hierarchy (from outermost to innermost):
 * 1. QueryClientProvider - Data fetching and caching
 * 2. ThemeProvider - Dark/light theme management
 * 3. AuthProvider - User authentication and authorization
 * 4. TooltipProvider - Tooltip functionality
 * 5. BrowserRouter - Client-side routing
 * 
 * @returns JSX.Element - The complete application structure
 */
const App = () => {
  const { i18n } = useTranslation();
  
  // Update HTML lang attribute when language changes
  React.useEffect(() => {
    document.documentElement.lang = i18n.language;
  }, [i18n.language]);

  return (
    // React Query provider for data fetching and caching
    <QueryClientProvider client={queryClient}>
      {/* Theme provider for dark/light mode support */}
      <ThemeProvider>
        {/* Authentication provider for user state management */}
        <AuthProvider>
          {/* Tooltip provider for enhanced UI interactions */}
          <TooltipProvider>
            {/* Global notification toasters for user feedback */}
            <Toaster />
            <Sonner />
          
          {/* Client-side routing setup */}
          <BrowserRouter>
            <Routes>
              {/* Main layout route that wraps all pages */}
              <Route path="/" element={<Layout />}>
                {/* Public routes - accessible without authentication */}
                <Route index element={<Landing />} />
                <Route path="features" element={<Features />} />
                <Route path="pricing" element={<Pricing />} />
                <Route path="about" element={<About />} />
                <Route path="login" element={<Login />} />
                <Route path="register" element={<Register />} />
                
                {/* Protected routes - require authentication */}
                <Route path="dashboard" element={
                  <ProtectedRoute>
                    <Dashboard />
                  </ProtectedRoute>
                } />
                <Route path="project/:id" element={
                  <ProtectedRoute>
                    <ProjectDetail />
                  </ProtectedRoute>
                } />
              </Route>
              
              {/* Catch-all route for 404 errors */}
              <Route path="*" element={<NotFound />} />
            </Routes>
          </BrowserRouter>
        </TooltipProvider>
      </AuthProvider>
    </ThemeProvider>
  </QueryClientProvider>
  );
};

export default App;
