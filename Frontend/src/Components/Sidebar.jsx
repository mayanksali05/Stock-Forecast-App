import { NavLink } from "react-router-dom";
import { RxDashboard } from "react-icons/rx";
import { IoIosTrendingUp } from "react-icons/io";
import { BsSortUp, BsSortDown } from "react-icons/bs";
import { LuTrendingUpDown } from "react-icons/lu";
import { GiGoldMine } from "react-icons/gi";
import "../Styles/sidebar.css";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", Icon: RxDashboard },
  { to: "/tStocks", label: "Trending stocks", Icon: IoIosTrendingUp },
  { to: "/topgainers", label: "Top 30 gainers", Icon: BsSortUp },
  { to: "/toplosers", label: "Top 30 losers", Icon: BsSortDown },
  { to: "/indicespred", label: "Index forecasts", Icon: LuTrendingUpDown },
  { to: "/commodity", label: "Commodities", Icon: GiGoldMine },
];

const Sidebar = () => (
  <nav className="sidebar" aria-label="Main">
    <NavLink to="/" className="sidebar-logo" aria-label="Everest Wealth home">
      <img src="/updated_logo.png" alt="Everest Wealth" />
    </NavLink>
    <ul>
      {NAV_ITEMS.map(({ to, label, Icon }) => (
        <li key={to}>
          <NavLink to={to} end className={({ isActive }) => `side-link${isActive ? " active" : ""}`}>
            <Icon aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        </li>
      ))}
    </ul>
    <p className="sidebar-note">Prices from Yahoo Finance, delayed up to 15 minutes.</p>
  </nav>
);

export default Sidebar;
