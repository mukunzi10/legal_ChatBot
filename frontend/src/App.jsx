import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Login from './pages/Login';
import Register from './pages/Register';
import Chat from './pages/Chat';
import Admin from './pages/Admin';
import ForgotPassword from './pages/ForgotPassword';
import SelectRole from './pages/SelectRole';
import SavedChats from './pages/SavedChats';
import Appearance from './pages/Appearance';
import { isAuthenticated, getUserRole } from './services/auth';
function ProtectedRoute({ children, requiredRole }) {
  if (!isAuthenticated()) return <Navigate to="/login" replace />;
  if (requiredRole && getUserRole() !== requiredRole) return <Navigate to="/chat" replace />;
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/chat" replace />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/select-role" element={
            <ProtectedRoute><SelectRole /></ProtectedRoute>
          } />
          <Route path="/chat" element={<Chat />} />
          <Route path="/saved" element={
            <ProtectedRoute><SavedChats /></ProtectedRoute>
          } />
          <Route path="/appearance" element={
            <ProtectedRoute><Appearance /></ProtectedRoute>
          } />
          <Route path="/admin" element={
            <ProtectedRoute requiredRole="admin"><Admin /></ProtectedRoute>
          } />
          <Route path="*" element={<Navigate to="/chat" replace />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
