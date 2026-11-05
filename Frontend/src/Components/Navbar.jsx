import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MdOutlineLightMode, MdOutlineDarkMode } from "react-icons/md";
import { IoSearch } from "react-icons/io5";
import useApi from "../hooks/useApi";
import useTheme, { toggleTheme } from "../hooks/useTheme";
import { prefetchStock } from "../api";
import { StockLogo } from "./common";
import "../Styles/navbar.css";

const MAX_RESULTS = 8;

/** Top bar: stock search (NIFTY 500) and theme switch. */
const Navbar = () => {
  const dark = useTheme();
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const { data: stocks } = useApi("/stocks/nse");
  const navigate = useNavigate();
  const inputRef = useRef(null);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q || !stocks) return [];
    const starts = [];
    const contains = [];
    for (const s of stocks) {
      const sym = s.symbol.toLowerCase();
      const name = s.company_name.toLowerCase();
      if (sym.startsWith(q) || name.startsWith(q)) starts.push(s);
      else if (sym.includes(q) || name.includes(q)) contains.push(s);
    }
    return [...starts, ...contains].slice(0, MAX_RESULTS);
  }, [query, stocks]);

  const open = (symbol) => {
    setQuery("");
    inputRef.current?.blur();
    navigate(`/stock/${encodeURIComponent(symbol)}`);
  };

  const onKeyDown = (e) => {
    if (!results.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((i) => (i + 1) % results.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => (i - 1 + results.length) % results.length);
    } else if (e.key === "Enter") {
      open(results[Math.min(active, results.length - 1)].symbol);
    } else if (e.key === "Escape") {
      setQuery("");
    }
  };

  return (
    <header className="topbar">
      <div className="search">
        <IoSearch className="search-icon" aria-hidden="true" />
        <input
          ref={inputRef}
          type="search"
          className="input search-input"
          placeholder="Search NIFTY 500 by name or symbol"
          aria-label="Search stocks"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
          }}
          onKeyDown={onKeyDown}
        />
        {results.length > 0 && (
          <ul className="search-results" role="listbox">
            {results.map((stock, i) => (
              <li
                key={stock.symbol}
                role="option"
                aria-selected={i === active}
                className={i === active ? "active" : ""}
                onMouseEnter={() => {
                  setActive(i);
                  prefetchStock(stock.symbol);
                }}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => open(stock.symbol)}
              >
                <StockLogo symbol={stock.symbol} size="sm" />
                <span className="search-name">{stock.company_name}</span>
                <span className="search-symbol">{stock.symbol}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <button
        type="button"
        className="icon-btn"
        onClick={toggleTheme}
        aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
        title={dark ? "Light theme" : "Dark theme"}
      >
        {dark ? <MdOutlineLightMode /> : <MdOutlineDarkMode />}
      </button>
    </header>
  );
};

export default Navbar;
