import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ConfigContext, useConfigQuery } from './hooks/useConfig';
import { NavBar } from './components/NavBar';
import { QueuePage } from './pages/QueuePage';
import { TraceDetailPage } from './pages/TraceDetailPage';
import { FeedbackDashboard } from './pages/FeedbackDashboard';

const queryClient = new QueryClient();

function AppShell() {
  const { data: config, isLoading } = useConfigQuery();

  if (isLoading || !config) {
    return <div className="min-h-screen flex items-center justify-center text-gray-500">Loading...</div>;
  }

  return (
    <ConfigContext.Provider value={config}>
      <div className="min-h-screen bg-gray-50">
        <NavBar />
        <main className="max-w-5xl mx-auto px-6 py-6">
          <Routes>
            <Route path="/" element={<Navigate to="/queue" replace />} />
            <Route path="/queue" element={<QueuePage />} />
            <Route path="/trace/:traceId" element={<TraceDetailPage />} />
            <Route path="/feedback" element={<FeedbackDashboard />} />
          </Routes>
        </main>
      </div>
    </ConfigContext.Provider>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
