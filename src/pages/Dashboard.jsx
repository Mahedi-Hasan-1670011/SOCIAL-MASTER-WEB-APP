// src/pages/Dashboard.jsx
import React, { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { Users, Clock, CheckCircle, ArrowUpRight, XCircle } from "../components/icons";

const StatCard = ({ title, value, change, icon: Icon, color, loading }) => (
  <div className="flex flex-col p-5 bg-white rounded-xl shadow-lg border border-gray-100 transition duration-300 hover:shadow-xl">
    <div className="flex items-center justify-between">
      <h3 className="text-sm font-medium text-gray-500">{title}</h3>
      <Icon className={`w-5 h-5 ${color}`} />
    </div>
    <div className="mt-1 flex items-end justify-between">
      {loading ? (
        <div className="h-9 w-20 bg-gray-200 rounded animate-pulse" />
      ) : (
        <p className="text-3xl font-bold text-gray-900">{value}</p>
      )}
      {change !== undefined && (
        <div className={`flex items-center text-sm font-semibold ${change >= 0 ? "text-green-500" : "text-red-500"}`}>
          {change > 0 && <ArrowUpRight className="w-4 h-4 mr-1" />}
          {change > 0 ? "+" : ""}{change}%
        </div>
      )}
    </div>
  </div>
);

const PLATFORM_META = {
  facebook:  { icon: "👍", color: "bg-indigo-600", label: "Facebook" },
  twitter:   { icon: "🐦", color: "bg-blue-400",   label: "Twitter" },
  linkedin:  { icon: "💼", color: "bg-blue-700",   label: "LinkedIn" },
  instagram: { icon: "📸", color: "bg-pink-500",   label: "Instagram" },
};

const PIE_COLORS = ["#4f46e5", "#3b82f6", "#1d4ed8", "#ec4899"];

const Dashboard = ({ realtimeStats, scheduledPosts = [], postHistory = [] }) => {
  const [summary, setSummary]             = useState(null);
  const [engagement, setEngagement]       = useState(null);
  const [connections, setConnections]     = useState({});
  const [loadingSummary, setLoadingSummary]       = useState(true);
  const [loadingEngagement, setLoadingEngagement] = useState(true);
  const [loadingConn, setLoadingConn]     = useState(true);
  const [refreshing, setRefreshing]       = useState(false);
  const [lastUpdated, setLastUpdated]     = useState(null);

  const token = () => localStorage.getItem("sm_token");

  const fetchSummary = async () => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/analytics/summary", {
        headers: { Authorization: `Bearer ${token()}` },
      });
      if (res.ok) setSummary(await res.json());
    } catch (e) {
      console.error("Summary fetch failed:", e);
    } finally {
      setLoadingSummary(false);
    }
  };

  const fetchEngagement = async () => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/analytics/engagement", {
        headers: { Authorization: `Bearer ${token()}` },
      });
      if (res.ok) setEngagement(await res.json());
    } catch (e) {
      console.error("Engagement fetch failed:", e);
    } finally {
      setLoadingEngagement(false);
    }
  };

  const fetchConnections = async () => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/auth/user/connections", {
        headers: { Authorization: `Bearer ${token()}` },
      });
      if (res.ok) setConnections(await res.json());
    } catch (e) {
      console.error("Connections fetch failed:", e);
    } finally {
      setLoadingConn(false);
    }
  };

  const loadAll = async () => {
    await Promise.all([fetchSummary(), fetchEngagement(), fetchConnections()]);
    setLastUpdated(new Date());
  };

  // Initial load
  useEffect(() => { loadAll(); }, []);

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => { loadAll(); }, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    setLoadingSummary(true);
    setLoadingEngagement(true);
    setLoadingConn(true);
    await loadAll();
    setRefreshing(false);
  };

  const scheduledCount = summary?.scheduled ?? realtimeStats?.scheduledPosts ?? 0;
  const publishedCount = summary?.published ?? realtimeStats?.publishedLastMonth ?? 0;
  const failedCount    = summary?.failed    ?? 0;
  const connectedCount = Object.values(connections).filter(Boolean).length;
  const followers      = engagement?.followers ?? 0;
  const engRate        = engagement?.engagement_rate ?? 0;
  const fbConnected    = engagement?.fb_connected ?? false;
  const postsThisWeek  = engagement?.posts_this_week ?? 0;

  const summaryCards = [
    { title: "Connected Accounts", value: loadingConn ? "–" : connectedCount, change: undefined, icon: Users, color: "text-indigo-600", loading: loadingConn },
    { title: "Scheduled Posts", value: loadingSummary ? "–" : scheduledCount, change: summary?.scheduled_change ?? undefined, icon: Clock, color: "text-yellow-500", loading: loadingSummary },
    { title: "Published Posts", value: loadingSummary ? "–" : publishedCount, change: summary?.published_change ?? undefined, icon: CheckCircle, color: "text-green-500", loading: loadingSummary },
    { title: "Failed Posts", value: loadingSummary ? "–" : failedCount, change: undefined, icon: XCircle, color: "text-red-500", loading: loadingSummary },
  ];

  const engagementCards = [
    { label: "Followers",   value: fbConnected ? followers : "—",                        icon: "👥", color: "text-indigo-600" },
    { label: "Likes",       value: fbConnected ? (engagement?.likes ?? 0) : "—",         icon: "❤️", color: "text-red-500" },
    { label: "Comments",    value: fbConnected ? (engagement?.comments ?? 0) : "—",      icon: "💬", color: "text-blue-500" },
    { label: "Shares",      value: fbConnected ? (engagement?.shares ?? 0) : "—",        icon: "🔁", color: "text-green-500" },
    { label: "Eng. Rate",   value: fbConnected ? `${engRate}%` : "—",                    icon: "📈", color: "text-pink-500" },
  ];

  const chartData = engagement?.chart ?? [];

  const platformList = Object.entries(PLATFORM_META).map(([key, meta]) => ({
    key, ...meta, active: !!connections[key],
  }));

  // Build pie data from postHistory
  const platformCounts = {};
  postHistory.forEach(post => {
    const platforms = typeof post.platforms === "string"
      ? post.platforms.split(",")
      : (post.platforms || []);
    platforms.forEach(p => {
      const key = p.trim().toLowerCase();
      if (key) platformCounts[key] = (platformCounts[key] || 0) + 1;
    });
  });
  const pieData = Object.entries(platformCounts).map(([name, value]) => ({ name, value }));

  // Next 3 upcoming scheduled posts
  const now = new Date();
  const upcomingPosts = [...scheduledPosts]
    .filter(p => {
      const d = p.scheduled_for_utc || p.scheduled_for;
      if (!d) return false;
      const dt = new Date(typeof d === "object" && d._seconds ? d._seconds * 1000 : d);
      return !isNaN(dt.getTime()) && dt > now;
    })
    .sort((a, b) => {
      const da = new Date(a.scheduled_for_utc || a.scheduled_for);
      const db2 = new Date(b.scheduled_for_utc || b.scheduled_for);
      return da - db2;
    })
    .slice(0, 3);

  const formatTime = (post) => {
    const d = post.scheduled_for_utc || post.scheduled_for;
    if (!d) return "N/A";
    const dt = new Date(typeof d === "object" && d._seconds ? d._seconds * 1000 : d);
    return isNaN(dt.getTime()) ? "N/A" : dt.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  };

  const lastUpdatedStr = lastUpdated
    ? lastUpdated.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" })
    : null;

  return (
    <div className="space-y-8 p-4 md:p-8">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          {/* Pulsing green live dot */}
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
          </span>
          <h1 className="text-3xl font-extrabold text-gray-900">Dashboard Overview</h1>
        </div>
        <div className="flex items-center gap-4">
          {lastUpdatedStr && (
            <span className="text-xs text-gray-400 font-medium">Last updated: {lastUpdatedStr}</span>
          )}
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-semibold hover:bg-indigo-700 disabled:opacity-50 transition"
          >
            {refreshing ? "⏳ Loading..." : "🔄 Refresh"}
          </button>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {summaryCards.map((card, i) => <StatCard key={i} {...card} />)}
      </div>

      {/* Engagement mini cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {engagementCards.map((c, i) => (
          <div key={i} className="bg-white rounded-xl p-4 shadow border border-gray-100 text-center">
            <div className="text-2xl">{c.icon}</div>
            {loadingEngagement ? (
              <div className="h-7 w-16 mx-auto mt-2 bg-gray-200 rounded animate-pulse" />
            ) : (
              <p className={`text-2xl font-bold mt-1 ${c.color}`}>{c.value}</p>
            )}
            <p className="text-xs text-gray-500 mt-1">{c.label}</p>
          </div>
        ))}
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Multi-series Bar Chart */}
        <div className="lg:col-span-2 bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 text-gray-800">📊 Weekly Engagement (Last 7 Days)</h2>
          {loadingEngagement ? (
            <div className="h-56 flex items-center justify-center text-gray-400 text-sm">
              <span className="animate-pulse">Loading chart data…</span>
            </div>
          ) : chartData.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center text-gray-400">
              <span className="text-4xl mb-2">📭</span>
              <p className="text-sm">No engagement data yet</p>
              <p className="text-xs mt-1">Post something to see analytics here</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={chartData} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="day" tick={{ fontSize: 12, fill: "#6b7280" }} />
                <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} />
                <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #e5e7eb", fontSize: "13px" }} cursor={{ fill: "#f5f3ff" }} />
                <Bar dataKey="engagement" fill="#4f46e5" radius={[4, 4, 0, 0]} name="Engagement" />
                <Bar dataKey="likes" fill="#10b981" radius={[4, 4, 0, 0]} name="Likes" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Connected Accounts */}
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 text-gray-800">🔗 Connected Accounts</h2>
          {loadingConn ? (
            <div className="space-y-3">
              {[1,2,3,4].map(i => <div key={i} className="h-12 bg-gray-100 rounded-lg animate-pulse" />)}
            </div>
          ) : (
            <ul className="space-y-3">
              {platformList.map((acc) => (
                <li key={acc.key} className="flex items-center justify-between p-3 border border-gray-100 rounded-lg hover:bg-gray-50 transition">
                  <div className="flex items-center space-x-3">
                    <span className={`text-xl p-2 rounded-full ${acc.color} text-white`}>{acc.icon}</span>
                    <p className="font-semibold text-gray-900">{acc.label}</p>
                  </div>
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${ acc.active ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500" }`}>
                    {acc.active ? "✅ Active" : "Disconnected"}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {!loadingConn && connectedCount === 0 && (
            <p className="mt-4 text-xs text-gray-400 text-center">Go to <strong>Settings</strong> to connect your accounts</p>
          )}
        </div>
      </div>

      {/* Second row: PieChart + Upcoming Posts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Platform Distribution PieChart */}
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 text-gray-800">🥧 Platform Distribution</h2>
          {pieData.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center text-gray-400">
              <span className="text-4xl mb-2">📭</span>
              <p className="text-sm">No post history data yet</p>
              <p className="text-xs mt-1">Published posts will appear here</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {pieData.map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ borderRadius: "8px", fontSize: "13px" }} />
                <Legend iconType="circle" />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Upcoming Posts Mini-List */}
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 text-gray-800">🗓️ Upcoming Posts</h2>
          {upcomingPosts.length === 0 ? (
            <div className="h-40 flex flex-col items-center justify-center text-gray-400">
              <span className="text-3xl mb-2">📅</span>
              <p className="text-sm">No upcoming posts scheduled</p>
            </div>
          ) : (
            <ul className="space-y-3">
              {upcomingPosts.map((post, idx) => {
                const platforms = Array.isArray(post.platforms)
                  ? post.platforms
                  : typeof post.platforms === "string"
                    ? post.platforms.split(",").map(s => s.trim())
                    : [];
                return (
                  <li key={post.post_id || post.id || idx} className="flex items-start gap-3 p-3 rounded-lg bg-indigo-50 border border-indigo-100">
                    <div className="mt-0.5 text-indigo-500 text-xl">📌</div>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-semibold text-indigo-700">{formatTime(post)}</p>
                      <p className="text-sm text-gray-700 truncate mt-0.5">{post.content || "—"}</p>
                      {platforms.length > 0 && (
                        <div className="flex gap-1 mt-1 flex-wrap">
                          {platforms.map((pl, pi) => (
                            <span key={pi} className="text-xs px-1.5 py-0.5 rounded bg-indigo-200 text-indigo-800 font-medium capitalize">{pl}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          {scheduledPosts.length > 3 && (
            <p className="mt-3 text-xs text-gray-400 text-center">+{scheduledPosts.length - 3} more scheduled</p>
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
