import { useTranslation } from "react-i18next";
import { NavLink, Link, useNavigate } from "react-router-dom";

import { FEATURES, type FeatureModule } from "../../config/features";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../common/StatusBadge";

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

const GROUP_ORDER: readonly FeatureModule["group"][] = [
  "monitoring",
  "intelligence",
  "planning",
];

export function Sidebar({ open, onClose }: SidebarProps) {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <aside
      className={["sidebar", open ? "sidebar--open" : ""].join(" ")}
      aria-label={t("app.name")}
    >
      <Link to="/" className="sidebar__brand" onClick={onClose}>
        <span className="brand-mark" aria-hidden="true">AS</span>
        <span className="sidebar__brand-text">
          <strong>{t("app.name")}</strong>
          <small>{t("app.tagline")}</small>
        </span>
      </Link>

      <nav className="sidebar__nav">
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            ["nav-link", isActive ? "nav-link--active" : ""].filter(Boolean).join(" ")
          }
          onClick={onClose}
        >
          {t("nav.dashboard")}
        </NavLink>

        {user && (
          <NavLink
            to="/farms"
            className={({ isActive }) =>
              ["nav-link", isActive ? "nav-link--active" : ""].filter(Boolean).join(" ")
            }
            onClick={onClose}
          >
            {t("nav.farms")}
          </NavLink>
        )}

        {GROUP_ORDER.map((group) => (
          <div className="sidebar__group" key={group}>
            <p className="sidebar__group-label">{t(`nav.groups.${group}`)}</p>
            {FEATURES.filter((feature) => feature.group === group).map((feature) => (
              <NavLink
                key={feature.id}
                to={feature.route}
                className={({ isActive }) =>
                  ["nav-link", isActive ? "nav-link--active" : ""].filter(Boolean).join(" ")
                }
                onClick={onClose}
              >
                <span>{t(`feature.${feature.id}.title`)}</span>
                {feature.status === "planned" && (
                  <StatusBadge tone="planned" label={t("status.planned")} />
                )}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      {user && (
        <div className="sidebar__footer">
          <span className="sidebar__user-email">{user.email}</span>
          <button type="button" className="nav-link" onClick={handleLogout}>
            {t("nav.logout")}
          </button>
        </div>
      )}
    </aside>
  );
}
