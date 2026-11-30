import React from 'react';
import { StudioProvider, useStudio } from './context/StudioContext';
import { StudioLayout } from './layouts/StudioLayout';
import { CompilerStudio } from './features/studio/CompilerStudio';
import { VisualizerPage } from './features/visualizer/VisualizerPage';
import { ErrorAnalysisPage } from './features/errors/ErrorAnalysisPage';
import { DocumentationPage } from './features/docs/DocumentationPage';
import { LearningCenterPage } from './features/learning/LearningCenterPage';
import { DashboardPage } from './features/dashboard/DashboardPage';
import { useHealthCheck } from './hooks/useHealthCheck';

const AppContent: React.FC = () => {
  const health = useHealthCheck();
  const { activePage } = useStudio();

  const renderActiveView = () => {
    switch (activePage) {
      case 'dashboard':
        return <DashboardPage />;
      case 'studio':
        return <CompilerStudio />;
      case 'visualizer':
        return <VisualizerPage />;
      case 'errors':
        return <ErrorAnalysisPage />;
      case 'docs':
        return <DocumentationPage />;
      case 'learning':
        return <LearningCenterPage />;
      default:
        return <CompilerStudio />;
    }
  };

  return <StudioLayout health={health}>{renderActiveView()}</StudioLayout>;
};

function App() {
  return (
    <StudioProvider>
      <AppContent />
    </StudioProvider>
  );
}

export default App;
