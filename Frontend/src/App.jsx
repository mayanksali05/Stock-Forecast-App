import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import Sidebar from "./Components/Sidebar";
import Navbar from "./Components/Navbar";
import Card from "./Components/Card";
import ContentGraph from "./Components/ContentGraph";
import TrendingStocks from "./Components/TrendingStocks";
import StockListPage from "./Components/StockListPage";
import { Loader } from "./Components/common";
import "./App.css";

// Pages with heavy charts are loaded on demand, keeping the dashboard bundle small.
const StockPage = lazy(() => import("./Components/StockPage"));
const IndexDetail = lazy(() => import("./Components/IndicesDetails"));
const IndexPredictionPage = lazy(() => import("./Components/IndexPredictionPage"));
const CommoditiesPage = lazy(() => import("./Components/CommoditiesPage"));

/** Sidebar + top bar shared by every page. */
const Layout = () => (
  <div className="app">
    <aside className="app-sidebar">
      <Sidebar />
    </aside>
    <div className="app-main">
      <Navbar />
      <Suspense fallback={<Loader />}>
        <Outlet />
      </Suspense>
    </div>
  </div>
);

const Page = ({ children }) => <main className="page">{children}</main>;

const Dashboard = () => (
  <Page>
    <Card />
    <ContentGraph />
    <TrendingStocks />
  </Page>
);

const App = () => (
  <BrowserRouter>
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route
          path="/tStocks"
          element={
            <Page>
              <StockListPage
                key="trending"
                title="Trending stocks"
                subtitle="The biggest moves today among 47 large caps."
                endpoint="/stocks/trending"
                refreshMs={60_000}
              />
            </Page>
          }
        />
        <Route
          path="/topgainers"
          element={
            <Page>
              <StockListPage
                key="gainers"
                title="Top 30 gainers"
                subtitle="NIFTY 500 stocks with the largest rise since the previous close."
                endpoint="/stocks/gainers"
              />
            </Page>
          }
        />
        <Route
          path="/toplosers"
          element={
            <Page>
              <StockListPage
                key="losers"
                title="Top 30 losers"
                subtitle="NIFTY 500 stocks with the largest fall since the previous close."
                endpoint="/stocks/losers"
              />
            </Page>
          }
        />
        <Route path="/stock/:symbol" element={<Page><StockPage /></Page>} />
        <Route path="/index/:symbol" element={<Page><IndexDetail /></Page>} />
        <Route path="/indicespred" element={<Page><IndexPredictionPage /></Page>} />
        <Route path="/commodity" element={<Page><CommoditiesPage /></Page>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  </BrowserRouter>
);

export default App;
