/**
 * Application Entry Point
 * 
 * This is the main entry point for the DevSimDienst project management application.
 * It initializes the React application by creating a root container and rendering
 * the main App component into the DOM. This file serves as the bridge between
 * the HTML document and the React application.
 * 
 * The application uses React 18's createRoot API for concurrent features
 * and improved performance. The root element is expected to be present
 * in the HTML document with the ID "root".
 */

// React DOM imports for application rendering
import { createRoot } from 'react-dom/client'

// Main application component
import App from './App.tsx'

// Global CSS styles for the application
import './index.css'

// Initialize i18n
import './i18n'

/**
 * Initialize and render the React application
 * 
 * This function creates a React root container and renders the main App
 * component into the DOM. The createRoot API is part of React 18's
 * concurrent features and provides better performance and stability.
 * 
 * The root element is expected to be present in the HTML document
 * with the ID "root". If the element is not found, the application
 * will fail to render.
 * 
 * Note: The non-null assertion operator (!) is used here because we
 * expect the root element to always be present in the HTML document.
 * In a production environment, you might want to add error handling
 * for cases where the element is not found.
 */
createRoot(document.getElementById("root")!).render(<App />);
