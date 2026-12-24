import { lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import LandingPage from '@/pages/LandingPage';
import Layout from '@/components/Layout';
import ProtectedRoute from '@/components/ProtectedRoute';
const EvidencePage=lazy(()=>import('@/pages/EvidencePage'));
const LoginPage=lazy(()=>import('@/pages/LoginPage'));
const DashboardPage=lazy(()=>import('@/pages/DashboardPage'));
const ScanListPage=lazy(()=>import('@/pages/ScanListPage'));
const NewScanPage=lazy(()=>import('@/pages/NewScanPage'));
const ScanDetailPage=lazy(()=>import('@/pages/ScanDetailPage'));
export default function App() {
  return <Suspense fallback={<div className="min-h-screen bg-gray-950 text-gray-400 grid place-items-center text-sm" role="status">Loading workspace…</div>}><Routes>
    <Route path="/" element={<LandingPage/>}/>
    <Route path="/login" element={<LoginPage/>}/>
    <Route element={<ProtectedRoute><Layout/></ProtectedRoute>}>
      <Route path="/evidence" element={<EvidencePage/>}/>
      <Route path="/overview" element={<DashboardPage/>}/>
      <Route path="/scans" element={<ScanListPage/>}/>
      <Route path="/scans/new" element={<NewScanPage/>}/>
      <Route path="/scans/:id" element={<ScanDetailPage/>}/>
    </Route>
    <Route path="*" element={<Navigate to="/" replace/>}/>
  </Routes></Suspense>;
}
