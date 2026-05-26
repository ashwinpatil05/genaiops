import { Link, useLocation } from 'react-router-dom';
import { useConfig } from '../hooks/useConfig';
import { useQueue } from '../api/hooks';

export function NavBar() {
  const config = useConfig();
  const location = useLocation();
  const { data } = useQueue(undefined);

  const links = [
    { to: '/queue', label: config.labels.queueTitle, badge: data?.total_unannotated },
    ...(config.features.feedbackDashboard
      ? [{ to: '/feedback', label: config.labels.feedbackTitle, badge: undefined }]
      : []),
  ];

  return (
    <header className="border-b bg-white">
      <div className="max-w-5xl mx-auto px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          {config.branding.logo && (
            <img src={config.branding.logo} alt="" className="h-6 w-6" />
          )}
          <h1 className="text-lg font-semibold" style={{ color: config.branding.primaryColor }}>
            {config.branding.appName}
          </h1>
        </div>
        <nav className="flex items-center gap-4">
          {links.map((link) => {
            const isActive = location.pathname.startsWith(link.to);
            return (
              <Link
                key={link.to}
                to={link.to}
                className={`text-sm px-3 py-1.5 rounded-md transition-colors ${
                  isActive
                    ? 'bg-gray-100 font-medium text-gray-900'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                }`}
              >
                {link.label}
                {link.badge != null && link.badge > 0 && (
                  <span className="ml-1.5 inline-flex items-center justify-center px-1.5 py-0.5 text-xs font-medium bg-blue-100 text-blue-700 rounded-full">
                    {link.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
