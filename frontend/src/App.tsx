import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { queryClient } from './lib/queryClient';
import { AuthProvider } from './lib/auth';
import { AppLayout } from './components/AppLayout';
import { ProtectedRoute, GuestRoute, OnboardingRoute } from './components/RouteGuards';

// Pages
import { LoginPage } from './pages/Login';
import { DashboardPage } from './pages/Dashboard';
import { JobsPage } from './pages/Jobs';
import { JobReviewPage } from './pages/JobReview';
import { ApplicationsPage } from './pages/Applications';
import { RunHistoryPage } from './pages/RunHistory';
import { SettingsPage } from './pages/Settings';

// Import global styles
import './styles/globals.css';

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Guest-only routes (redirect to dashboard if logged in) */}
            <Route element={<GuestRoute />}>
              <Route path="/login" element={<LoginPage />} />
            </Route>

            {/* Onboarding route */}
            <Route element={<OnboardingRoute />}>
              <Route path="/onboarding" element={<div>Onboarding placeholder</div>} />
            </Route>

            {/* Protected routes */}
            <Route element={<ProtectedRoute />}>
              <Route
                path="/dashboard"
                element={<AppLayout><DashboardPage /></AppLayout>}
              />
              <Route
                path="/jobs"
                element={<AppLayout><JobsPage /></AppLayout>}
              />
              <Route
                path="/jobs/:id"
                element={<AppLayout><JobReviewPage /></AppLayout>}
              />
              <Route
                path="/applications"
                element={<AppLayout><ApplicationsPage /></AppLayout>}
              />
              <Route
                path="/runs"
                element={<AppLayout><RunHistoryPage /></AppLayout>}
              />
              <Route
                path="/settings"
                element={<AppLayout><SettingsPage /></AppLayout>}
              />
            </Route>

            {/* Default redirect */}
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
