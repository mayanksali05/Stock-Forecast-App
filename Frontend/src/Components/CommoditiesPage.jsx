import useApi from "../hooks/useApi";
import { formatINR } from "../utils/format";
import { ChangePill, ErrorMessage, Skeleton, StockLogo } from "./common";
import "../Styles/commoditiesPage.css";

const UNITS = { gold: "per troy ounce", platinum: "per troy ounce", oat: "per bushel", aluminum: "per pound" };

const CommoditiesPage = () => {
  // All four commodities in one request; the server fetches them in parallel.
  const { data, error, loading } = useApi("/commodities", 300_000);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Commodities</h1>
          <p>Global prices converted to rupees at today’s USD/INR rate.</p>
        </div>
      </div>
      <ErrorMessage error={error} />

      <div className="commo-grid">
        {loading &&
          [0, 1, 2, 3].map((i) => (
            <div className="panel commo-card" key={i}>
              <Skeleton width="50%" />
              <Skeleton width="70%" height={34} />
              <Skeleton width="30%" />
            </div>
          ))}
        {(data ?? []).map((c) => (
          <article className="panel commo-card" key={c.name}>
            <div className="name-block">
              <StockLogo symbol={c.name.toUpperCase()} />
              <span>
                <strong>{c.name}</strong>
                <span>{c.error ? "Unavailable" : UNITS[c.name.toLowerCase()] || c.category}</span>
              </span>
            </div>
            {c.error ? (
              <p className="error-message">{c.error}</p>
            ) : (
              <>
                <span className="figure commo-price">{formatINR(c.price)}</span>
                <span className="commo-change">
                  <ChangePill value={c.change} />
                  <span className="muted">since previous close</span>
                </span>
              </>
            )}
          </article>
        ))}
      </div>
    </>
  );
};

export default CommoditiesPage;
