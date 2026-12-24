import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Shield, PlusCircle, LogOut, ShieldCheck } from 'lucide-react';
import clsx from 'clsx';

export default function Layout() {
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  const navItems = [
    { name: 'Overview', path: '/overview', icon: LayoutDashboard },
    { name: 'Evidence', path: '/evidence', icon: ShieldCheck },
    { name: 'Analysis history', path: '/scans', icon: Shield },
    { name: 'New analysis', path: '/scans/new', icon: PlusCircle },
  ];

  return (
    <div className="workspace flex h-screen bg-gray-950 text-gray-100 font-sans">
      <aside className="w-20 lg:w-56 shrink-0 border-r border-gray-800 workspace-sidebar flex flex-col">
        <Link to="/" aria-label="PQMigrate introduction" className="h-16 flex items-center px-6 border-b border-gray-800">
          <ShieldCheck className="w-6 h-6 text-blue-500 mr-2" />
          <span className="hidden lg:inline workspace-brand">PQMigrate</span>
        </Link>
        <nav className="flex-1 px-4 py-6 space-y-2">
          {navItems.map((item) => {
            const isActive = item.path === '/scans'
              ? location.pathname === '/scans' || /^\/scans\/\d/.test(location.pathname)
              : location.pathname === item.path;
            return (
              <Link
                key={item.path}
                aria-label={item.name}
                title={item.name}
                to={item.path}
                className={clsx(
                  'flex items-center px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                  isActive 
                    ? 'workspace-nav-active'
                    : 'text-gray-400 hover:bg-gray-800 hover:text-gray-200'
                )}
              >
                <item.icon className="w-5 h-5 mr-3" />
                <span className="hidden lg:inline">{item.name}</span>
              </Link>
            );
          })}
        </nav>
        <div className="p-4 border-t border-gray-800">
          <button 
            onClick={handleLogout}
            aria-label="Sign out"
            className="flex items-center w-full px-3 py-2 text-sm font-medium text-gray-400 hover:text-gray-200 hover:bg-gray-800 rounded-lg transition-colors"
          >
            <LogOut className="w-5 h-5 mr-3" />
            <span className="hidden lg:inline">Sign out</span>
          </button>
        </div>
      </aside>
      <main className="flex-1 min-w-0 overflow-y-auto relative">
        <Outlet />
      </main>
    </div>
  );
}
