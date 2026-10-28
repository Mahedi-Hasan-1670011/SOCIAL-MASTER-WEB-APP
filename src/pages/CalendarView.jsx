// src/pages/CalendarView.jsx
import React, { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from "recharts";

// ── Helpers ──────────────────────────────────────────
const toDateSafe = (v) => {
  if (!v) return null;
  if (v instanceof Date) return isNaN(v.getTime()) ? null : v;
  const sec = typeof v === "object" ? v._seconds ?? v.seconds ?? null : null;
  if (sec != null) { const d = new Date(Number(sec) * 1000); return isNaN(d.getTime()) ? null : d; }
  if (typeof v === "number") { const d = new Date(v); return isNaN(d.getTime()) ? null : d; }
  if (typeof v === "string") { const d = new Date(v); return isNaN(d.getTime()) ? null : d; }
  return null;
};

const formatScheduledLabel = (post) => {
  if (post?.scheduled_for_local) return post.scheduled_for_local;
  const d = toDateSafe(post?.scheduled_for_utc || post?.scheduled_for);
  if (!d) return "N/A";
  return d.toLocaleString(undefined, { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
};

const STATUS_COLORS = { Published: "#10b981", Scheduled: "#4f46e5", Failed: "#ef4444" };

const MONTH_NAMES = [
  "January","February","March","April","May","June",
  "July","August","September","October","November","December",
];

// ─────────────────────────────────────────────────────
const CalendarView = ({ scheduledPosts = [], postHistory = [], refreshScheduledPosts }) => {
  const currentDate = new Date().toLocaleDateString("en-US", {
    weekday: "long", year: "numeric", month: "long", day: "numeric",
  });

  const safeScheduled = Array.isArray(scheduledPosts) ? scheduledPosts : [];
  const safeHistory   = Array.isArray(postHistory)    ? postHistory    : [];

  const [logOpen, setLogOpen]               = useState(false);
  const [logLoading, setLogLoading]         = useState(false);
  const [logError, setLogError]             = useState("");
  const [activeLogPostId, setActiveLogPostId] = useState(null);
  const [logs, setLogs]                     = useState([]);

  // Mini calendar state
  const today = new Date();
  const [calMonth, setCalMonth] = useState(today.getMonth());
  const [calYear, setCalYear]   = useState(today.getFullYear());
  const [selectedDay, setSelectedDay] = useState(null);

  // Auto-refresh every 60 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      refreshScheduledPosts?.();
    }, 60000);
    return () => clearInterval(interval);
  }, [refreshScheduledPosts]);

  // Calendar grid
  const firstDay    = new Date(calYear, calMonth, 1).getDay();
  const daysInMonth = new Date(calYear, calMonth + 1, 0).getDate();
  const calDays = Array.from({ length: firstDay }, () => null)
    .concat(Array.from({ length: daysInMonth }, (_, i) => i + 1));

  const hasPostOnDay = (day) => {
    if (!day) return false;
    return safeScheduled.some(post => {
      const d = toDateSafe(post.scheduled_for_utc || post.scheduled_for);
      return d && d.getDate() === day && d.getMonth() === calMonth && d.getFullYear() === calYear;
    });
  };

  const prevMonth = () => {
    if (calMonth === 0) { setCalMonth(11); setCalYear(y => y - 1); }
    else setCalMonth(m => m - 1);
    setSelectedDay(null);
  };
  const nextMonth = () => {
    if (calMonth === 11) { setCalMonth(0); setCalYear(y => y + 1); }
    else setCalMonth(m => m + 1);
    setSelectedDay(null);
  };

  // Posts filtered by selected day
  const filteredScheduled = selectedDay
    ? safeScheduled.filter(post => {
        const d = toDateSafe(post.scheduled_for_utc || post.scheduled_for);
        return d && d.getDate() === selectedDay && d.getMonth() === calMonth && d.getFullYear() === calYear;
      })
    : safeScheduled;

  // Status chart data
  const statusCounts = { published: 0, scheduled: 0, failed: 0 };
  safeHistory.forEach(p => { if (statusCounts[p.status] !== undefined) statusCounts[p.status]++; });
  const statusChartData = [
    { status: "Published", count: statusCounts.published },
    { status: "Scheduled", count: statusCounts.scheduled },
    { status: "Failed",    count: statusCounts.failed },
  ];

  const fetchLogs = async (postId) => {
    const token = localStorage.getItem("sm_token");
    if (!token) { alert("Not logged in"); return; }
    setActiveLogPostId(postId);
    setLogOpen(true);
    setLogLoading(true);
    setLogError("");
    setLogs([]);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/logs/${postId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) { setLogError(data.detail || "Failed to load logs"); return; }
      setLogs(Array.isArray(data.logs) ? data.logs : []);
    } catch (e) {
      setLogError(e.message || "Failed to load logs");
    } finally {
      setLogLoading(false);
    }
  };

  const handleDelete = async (post) => {
    const id = post.post_id || post.id;
    if (!id) return alert("Missing post id");
    if (!window.confirm(`Delete this scheduled post?\n\n"${post.content?.slice(0, 80) || post.id}"`)) return;
    const token = localStorage.getItem("sm_token");
    if (!token) return alert("Not logged in");
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/scheduler/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) { console.error("Delete failed:", data); return alert("❌ Delete failed: " + (data.detail || "Unknown error")); }
      await refreshScheduledPosts?.();
    } catch (e) {
      alert("❌ Delete failed: " + e.message);
    }
  };

  return (
    <div className="space-y-8 p-4 md:p-8">
      <h1 className="text-3xl font-extrabold text-gray-900">Scheduling Calendar</h1>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Mini Calendar */}
        <div className="lg:col-span-3 bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          {/* Month nav */}
          <div className="flex items-center justify-between mb-4">
            <button
              onClick={prevMonth}
              className="px-3 py-1 rounded-lg text-sm bg-gray-100 hover:bg-gray-200 font-semibold text-gray-700"
            >
              ‹ Prev
            </button>
            <h2 className="text-xl font-semibold text-gray-800">
              {MONTH_NAMES[calMonth]} {calYear}
            </h2>
            <button
              onClick={nextMonth}
              className="px-3 py-1 rounded-lg text-sm bg-gray-100 hover:bg-gray-200 font-semibold text-gray-700"
            >
              Next ›
            </button>
          </div>

          {/* Day headers */}
          <div className="grid grid-cols-7 mb-1">
            {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(d => (
              <div key={d} className="text-center text-xs font-semibold text-gray-400 py-1">{d}</div>
            ))}
          </div>

          {/* Day cells */}
          <div className="grid grid-cols-7 gap-1">
            {calDays.map((day, idx) => {
              const isToday = day === today.getDate() && calMonth === today.getMonth() && calYear === today.getFullYear();
              const hasPost = hasPostOnDay(day);
              const isSelected = day && selectedDay === day;
              return (
                <button
                  key={idx}
                  onClick={() => day && setSelectedDay(isSelected ? null : day)}
                  disabled={!day}
                  className={`relative h-10 w-full rounded-lg flex items-center justify-center text-sm font-medium transition
                    ${!day ? "invisible" : ""}
                    ${isSelected ? "bg-indigo-600 text-white shadow" : isToday ? "bg-indigo-100 text-indigo-700 font-bold" : "hover:bg-gray-100 text-gray-700"}
                  `}
                >
                  {day}
                  {hasPost && (
                    <span className={`absolute bottom-1 left-1/2 -translate-x-1/2 w-1.5 h-1.5 rounded-full ${isSelected ? "bg-white" : "bg-indigo-500"}`} />
                  )}
                </button>
              );
            })}
          </div>

          {selectedDay && (
            <p className="mt-3 text-sm text-center text-indigo-600 font-medium">
              Showing posts for {MONTH_NAMES[calMonth]} {selectedDay}, {calYear}
              <button onClick={() => setSelectedDay(null)} className="ml-2 text-xs text-gray-400 hover:text-gray-600">(clear)</button>
            </p>
          )}

          <div className="mt-4 text-sm text-center text-gray-500">
            <span className="font-semibold">Today:</span> {currentDate}
          </div>
        </div>

        {/* Upcoming Posts */}
        <div className="lg:col-span-1 bg-white p-6 rounded-xl shadow-lg border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 text-gray-800">
            {selectedDay ? `Posts on ${selectedDay}` : "Upcoming Posts"}
          </h2>
          <div className="space-y-4 max-h-[450px] overflow-y-auto pr-2">
            {filteredScheduled.length === 0 && (
              <p className="text-gray-500 text-sm text-center">No scheduled posts found.</p>
            )}
            {filteredScheduled.map((post, idx) => (
              <div
                key={post.post_id || post.id || `${idx}`}
                className="p-3 border border-gray-100 rounded-lg bg-indigo-50 hover:bg-indigo-100 transition duration-300"
              >
                <div className="flex justify-between items-start">
                  <p className="text-sm font-semibold text-indigo-700">{formatScheduledLabel(post)}</p>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-200 text-indigo-800">
                    {post.platforms?.[0] || "unknown"}
                  </span>
                </div>
                <p className="text-xs text-gray-600 mt-1 line-clamp-2">{post.content}</p>
                <div className="flex justify-end space-x-2 mt-2">
                  <button
                    onClick={() => alert(`Editing Post ${post.post_id || post.id || ""}`)}
                    className="text-xs text-blue-500 hover:text-blue-700"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDelete(post)}
                    className="text-xs text-red-500 hover:text-red-700 flex items-center gap-1"
                  >
                    🗑️ Delete
                  </button>
                </div>
              </div>
            ))}
            <div className="p-3 text-center text-sm text-gray-500 border-2 border-dashed rounded-lg mt-4">
              No more scheduled posts.
            </div>
          </div>
        </div>
      </div>

      {/* Post Status BarChart */}
      <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
        <h2 className="text-xl font-semibold mb-4 text-gray-800">📊 Post Status Overview</h2>
        {safeHistory.length === 0 ? (
          <div className="h-40 flex flex-col items-center justify-center text-gray-400">
            <span className="text-3xl mb-2">📭</span>
            <p className="text-sm">No post history data yet</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={statusChartData} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="status" tick={{ fontSize: 13, fill: "#6b7280" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#6b7280" }} />
              <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #e5e7eb", fontSize: "13px" }} cursor={{ fill: "#f5f3ff" }} />
              <Bar dataKey="count" radius={[4, 4, 0, 0]} name="Posts">
                {statusChartData.map((entry) => (
                  <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || "#6b7280"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Post History */}
      <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
        <h2 className="text-xl font-semibold mb-4 text-gray-800">Post History &amp; Logs</h2>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                {["ID","Platforms","Status","Scheduled","Likes","Shares","Comments","Actions"].map((h) => (
                  <th key={h} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {safeHistory.length === 0 && (
                <tr><td colSpan="8" className="text-center py-6 text-gray-500 text-sm">No post history available.</td></tr>
              )}
              {safeHistory.map((post, idx) => {
                const scheduledDt = toDateSafe(post.scheduled_for);
                const publishedDt = toDateSafe(post.published_at || post.publishedAt || post.created_at);
                const pr = post.publish_result || post.publishResult || post.last_publish_result || post.lastPublishResult || {};
                return (
                  <tr key={post.post_id || post.id || `${idx}`} className="hover:bg-gray-50">
                    <td className="px-6 py-4 text-sm font-medium text-gray-900">{post.post_id || post.id}</td>
                    <td className="px-6 py-4 text-sm text-gray-700">{post.platforms?.join(", ") || "-"}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2 inline-flex text-xs font-semibold rounded-full ${
                        post.status === "published" ? "bg-green-100 text-green-800"
                        : post.status === "scheduled" ? "bg-yellow-100 text-yellow-800"
                        : "bg-red-100 text-red-800"
                      }`}>{post.status}</span>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {scheduledDt ? scheduledDt.toLocaleString() : (publishedDt ? publishedDt.toLocaleString() : "-")}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">{pr.likes ?? 0}</td>
                    <td className="px-6 py-4 text-sm text-gray-600">{pr.shares ?? 0}</td>
                    <td className="px-6 py-4 text-sm text-gray-600">{pr.comments ?? 0}</td>
                    <td className="px-6 py-4 text-right text-sm font-medium">
                      <button onClick={() => fetchLogs(post.post_id || post.id)} className="text-indigo-600 hover:text-indigo-900 mr-3">View Logs</button>
                      {post.status !== "published" && (
                        <button onClick={() => alert(`Deleting Post ${post.post_id || post.id || ""}`)} className="text-red-600 hover:text-red-900">Delete</button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Logs Modal */}
      {logOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          <div className="absolute inset-0 bg-black/40" onClick={() => setLogOpen(false)} />
          <div className="relative z-10 w-[95%] max-w-2xl bg-white rounded-xl shadow-2xl border border-gray-200">
            <div className="flex items-center justify-between px-5 py-4 border-b">
              <div>
                <h3 className="text-lg font-bold text-gray-900">Post Logs</h3>
                <p className="text-xs text-gray-500">Post ID: {activeLogPostId || "-"}</p>
              </div>
              <button onClick={() => setLogOpen(false)} className="px-3 py-1 rounded-lg text-sm bg-gray-100 hover:bg-gray-200">Close</button>
            </div>
            <div className="p-5 max-h-[60vh] overflow-y-auto">
              {logLoading && <p className="text-sm text-gray-600">Loading logs...</p>}
              {!logLoading && logError && <p className="text-sm text-red-600">{logError}</p>}
              {!logLoading && !logError && logs.length === 0 && <p className="text-sm text-gray-600">No logs found.</p>}
              {!logLoading && !logError && logs.length > 0 && (
                <div className="space-y-3">
                  {logs.map((lg, i) => (
                    <div key={lg.id || i} className="p-3 rounded-lg border border-gray-100 bg-gray-50">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700">{lg.event_type || "event"}</span>
                        <span className="text-xs text-gray-500">
                          {(() => {
                            const d = lg.logged_at?.toDate?.() || (lg.logged_at?._seconds ? new Date(lg.logged_at._seconds * 1000) : null) || null;
                            return d ? d.toLocaleString() : "-";
                          })()}
                        </span>
                      </div>
                      <pre className="mt-2 text-xs text-gray-700 whitespace-pre-wrap">{JSON.stringify(lg.details || {}, null, 2)}</pre>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CalendarView;
