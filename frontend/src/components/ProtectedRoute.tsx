import React from 'react';
import { Navigate } from 'react-router-dom';
import { hasCurrentSession } from '@/api/session';

export default function ProtectedRoute({ children }: { children: React.ReactNode }) {
  if (!hasCurrentSession()) {
    localStorage.removeItem('token');
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}
